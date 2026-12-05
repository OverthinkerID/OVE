from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

SUPPORTED_EXPORT_FORMATS = {"wav", "flac", "mp3"}


@dataclass(frozen=True)
class ClipSpec:
    clip_id: str
    source_path: Path
    start_ms: int = 0
    trim_start_ms: int = 0
    trim_end_ms: int | None = None
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    gain_db: float = 0.0


@dataclass(frozen=True)
class TrackSpec:
    track_id: str
    name: str
    track_type: str = "narration"
    volume_db: float = 0.0
    pan: float = 0.0
    is_muted: bool = False
    is_solo: bool = False
    fx_chain: dict[str, Any] = field(default_factory=dict)
    automation: list[dict[str, Any]] = field(default_factory=list)
    clips: list[ClipSpec] = field(default_factory=list)


def _load_mono_resampled(path: Path, target_sample_rate: int) -> np.ndarray:
    if not path.exists():
        raise FileNotFoundError(f"Audio clip source not found: {path}")
    raw, sr = sf.read(str(path), dtype="float32", always_2d=False)
    arr = np.asarray(raw, dtype=np.float32)
    if arr.ndim == 2:
        arr = np.asarray(np.mean(arr, axis=1, dtype=np.float32), dtype=np.float32)
    if sr != target_sample_rate and arr.size > 0:
        gcd = math.gcd(target_sample_rate, sr)
        arr = resample_poly(arr, target_sample_rate // gcd, sr // gcd).astype(np.float32)
    return arr


def _render_clip(clip: ClipSpec, sample_rate: int) -> np.ndarray:
    mono = _load_mono_resampled(clip.source_path, sample_rate)
    if mono.size == 0:
        return mono

    start_idx = max(0, int(sample_rate * max(0, clip.trim_start_ms) / 1000.0))
    end_idx = (
        min(mono.shape[0], int(sample_rate * clip.trim_end_ms / 1000.0))
        if clip.trim_end_ms is not None and clip.trim_end_ms > 0
        else mono.shape[0]
    )
    if end_idx <= start_idx:
        return np.zeros(0, dtype=np.float32)

    seg = mono[start_idx:end_idx].copy()

    if abs(clip.gain_db) > 0.01:
        seg = (seg * (10.0 ** (clip.gain_db / 20.0))).astype(np.float32)

    if clip.fade_in_ms > 0 and seg.size > 0:
        fi = min(seg.shape[0], int(sample_rate * clip.fade_in_ms / 1000.0))
        if fi > 0:
            seg[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)

    if clip.fade_out_ms > 0 and seg.size > 0:
        fo = min(seg.shape[0], int(sample_rate * clip.fade_out_ms / 1000.0))
        if fo > 0:
            seg[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    return seg


def _apply_eq(samples: np.ndarray, sample_rate: int, eq_cfg: dict[str, Any]) -> np.ndarray:
    if samples.size < 32:
        return samples
    out = samples.copy()
    hp_hz = float(eq_cfg.get("highpass_hz", 0.0))
    if 20.0 <= hp_hz < sample_rate * 0.45:
        sos = butter(2, hp_hz / (sample_rate / 2.0), btype="highpass", output="sos")
        out = np.asarray(sosfilt(sos, out), dtype=np.float32)

    low_db = float(eq_cfg.get("low_gain_db", 0.0))
    if abs(low_db) > 0.1:
        sos_low = butter(2, 250.0 / (sample_rate / 2.0), btype="lowpass", output="sos")
        low_band = np.asarray(sosfilt(sos_low, out), dtype=np.float32)
        out = out + low_band * float(10.0 ** (low_db / 20.0) - 1.0)

    high_db = float(eq_cfg.get("high_gain_db", 0.0))
    if abs(high_db) > 0.1:
        sos_high = butter(2, 4000.0 / (sample_rate / 2.0), btype="highpass", output="sos")
        high_band = np.asarray(sosfilt(sos_high, out), dtype=np.float32)
        out = out + high_band * float(10.0 ** (high_db / 20.0) - 1.0)

    return out.astype(np.float32)


def _apply_noise_reduction(
    samples: np.ndarray, sample_rate: int, nr_cfg: dict[str, Any]
) -> np.ndarray:
    if not nr_cfg.get("enabled", False) or samples.size < 64:
        return samples
    thresh_db = float(nr_cfg.get("threshold_db", -45.0))
    reduction_db = float(nr_cfg.get("reduction_db", -12.0))
    win = max(1, int(sample_rate * 0.02))
    pad = np.pad(np.abs(samples), (win // 2, win - 1 - win // 2))
    env = np.convolve(pad, np.ones(win, dtype=np.float32) / float(win), mode="valid")
    thresh = 10.0 ** (thresh_db / 20.0)
    atten = 10.0 ** (reduction_db / 20.0)
    mask = np.where(env < thresh, atten, 1.0).astype(np.float32)
    return (samples * mask).astype(np.float32)


def _apply_deesser(samples: np.ndarray, sample_rate: int, ds_cfg: dict[str, Any]) -> np.ndarray:
    if not ds_cfg.get("enabled", False) or samples.size < 64:
        return samples
    low_hz = max(3500.0, float(ds_cfg.get("freq_hz", 6500.0)) - 1500.0)
    high_hz = min(sample_rate * 0.45, low_hz + 3500.0)
    if high_hz <= low_hz:
        return samples
    sos = butter(
        2,
        [low_hz / (sample_rate / 2.0), high_hz / (sample_rate / 2.0)],
        btype="bandpass",
        output="sos",
    )
    sib_band = np.asarray(sosfilt(sos, samples), dtype=np.float32)
    thresh = 10.0 ** (float(ds_cfg.get("threshold_db", -18.0)) / 20.0)
    atten = 10.0 ** (-abs(float(ds_cfg.get("reduction_db", 6.0))) / 20.0)
    over = np.abs(sib_band) > thresh
    out = samples.copy()
    out[over] = out[over] - sib_band[over] * (1.0 - atten)
    return out.astype(np.float32)


def _apply_compressor(
    samples: np.ndarray, sample_rate: int, comp_cfg: dict[str, Any]
) -> np.ndarray:
    if not comp_cfg.get("enabled", False) or samples.size < 64:
        return samples
    thresh_db = float(comp_cfg.get("threshold_db", -18.0))
    ratio = max(1.0, float(comp_cfg.get("ratio", 3.0)))
    makeup_db = float(comp_cfg.get("makeup_db", 0.0))

    win = max(1, int(sample_rate * 0.02))
    pad = np.pad(samples**2, (win // 2, win - 1 - win // 2))
    rms = np.sqrt(
        np.convolve(pad, np.ones(win, dtype=np.float32) / float(win), mode="valid") + 1e-12
    )
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))

    over_db = np.maximum(0.0, rms_db - thresh_db)
    gain_reduction_db = -over_db * (1.0 - 1.0 / ratio)
    total_gain = 10.0 ** ((gain_reduction_db + makeup_db) / 20.0)
    return (samples * total_gain.astype(np.float32)).astype(np.float32)


def _apply_track_automation(
    samples: np.ndarray, sample_rate: int, automation: list[dict[str, Any]]
) -> np.ndarray:
    if not automation or samples.size == 0:
        return samples
    points = sorted(automation, key=lambda p: int(p.get("time_ms", 0)))
    xs = [max(0, int(sample_rate * int(p.get("time_ms", 0)) / 1000.0)) for p in points]
    ys = [float(p.get("volume_db", 0.0)) for p in points]
    idx = np.arange(samples.shape[0], dtype=np.float32)
    db_curve = np.asarray(np.interp(idx, xs, ys), dtype=np.float32)
    return np.asarray(samples * (10.0 ** (db_curve / 20.0)), dtype=np.float32)


def _apply_fx_chain(samples: np.ndarray, sample_rate: int, fx_chain: dict[str, Any]) -> np.ndarray:
    if not fx_chain or samples.size == 0:
        return samples
    out = samples
    if isinstance(fx_chain.get("noise_reduction"), dict):
        out = _apply_noise_reduction(out, sample_rate, fx_chain["noise_reduction"])
    if isinstance(fx_chain.get("eq"), dict):
        out = _apply_eq(out, sample_rate, fx_chain["eq"])
    if isinstance(fx_chain.get("deesser"), dict):
        out = _apply_deesser(out, sample_rate, fx_chain["deesser"])
    if isinstance(fx_chain.get("compressor"), dict):
        out = _apply_compressor(out, sample_rate, fx_chain["compressor"])
    if isinstance(fx_chain.get("limiter"), dict) and fx_chain["limiter"].get("enabled", False):
        ceil_db = float(fx_chain["limiter"].get("ceiling_db", -1.0))
        ceil_lin = 10.0 ** (ceil_db / 20.0)
        peak = float(np.max(np.abs(out)))
        if peak > ceil_lin:
            out = (out * (ceil_lin / peak)).astype(np.float32)
    return np.asarray(out, dtype=np.float32)


def _write_audio_file(samples: np.ndarray, output_path: Path, fmt: str, sample_rate: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "wav":
        with sf.SoundFile(
            str(output_path),
            mode="w",
            samplerate=sample_rate,
            channels=1,
            format="WAV",
            subtype="PCM_16",
        ) as wav_out:
            wav_out.title = "Overthinker Voice Engine Composer Export"
            wav_out.artist = "Overthinker Studio"
            wav_out.write(samples)
    elif fmt == "flac":
        with sf.SoundFile(
            str(output_path),
            mode="w",
            samplerate=sample_rate,
            channels=1,
            format="FLAC",
        ) as flac_out:
            flac_out.title = "Overthinker Voice Engine Composer Export"
            flac_out.artist = "Overthinker Studio"
            flac_out.write(samples)
    else:
        sf.write(str(output_path), samples, sample_rate, format="MP3")


def measure_loudness(samples: np.ndarray) -> dict[str, float]:
    if samples.size == 0:
        return {
            "peak_dbfs": -120.0,
            "rms_dbfs": -120.0,
            "estimated_lufs": -120.0,
            "dynamic_range_db": 0.0,
        }
    peak = float(np.max(np.abs(samples)))
    rms = float(np.sqrt(np.mean(samples**2) + 1e-12))
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-7)), 2)
    rms_dbfs = round(20.0 * math.log10(max(rms, 1e-7)), 2)
    return {
        "peak_dbfs": peak_dbfs,
        "rms_dbfs": rms_dbfs,
        "estimated_lufs": round(rms_dbfs - 0.691, 2),
        "dynamic_range_db": round(max(0.0, peak_dbfs - rms_dbfs), 2),
    }


def render_composer_buffers(
    tracks: list[TrackSpec],
    *,
    target_sample_rate: int = 48000,
    leading_silence_ms: int = 0,
    trailing_silence_ms: int = 0,
    master_lufs_target: float | None = None,
) -> tuple[np.ndarray, dict[str, np.ndarray], dict[str, float]]:
    has_solo = any(t.is_solo for t in tracks)
    active_tracks = [
        t for t in tracks if not t.is_muted and (not has_solo or t.is_solo) and t.clips
    ]
    if not active_tracks:
        raise ValueError("No active tracks with clips to render.")

    rendered_clips_per_track: list[tuple[TrackSpec, list[tuple[int, np.ndarray]]]] = []
    max_end_sample = 0

    for track in active_tracks:
        placed: list[tuple[int, np.ndarray]] = []
        for clip in track.clips:
            buf = _render_clip(clip, target_sample_rate)
            if buf.size == 0:
                continue
            start_sample = max(0, int(target_sample_rate * max(0, clip.start_ms) / 1000.0))
            end_sample = start_sample + buf.shape[0]
            max_end_sample = max(max_end_sample, end_sample)
            placed.append((start_sample, buf))
        if placed:
            rendered_clips_per_track.append((track, placed))

    if max_end_sample <= 0:
        raise ValueError("Rendered timeline is empty.")

    # Render each track individually (with crossfade on overlapping clips, FX chain, automation)
    track_buffers: dict[str, np.ndarray] = {}
    narration_bus = np.zeros(max_end_sample, dtype=np.float32)

    for track, placed in rendered_clips_per_track:
        track_buf = np.zeros(max_end_sample, dtype=np.float32)
        prev_end = 0
        for start_sample, clip_buf in sorted(placed, key=lambda x: x[0]):
            end_sample = start_sample + clip_buf.shape[0]
            if start_sample < prev_end:
                overlap = min(prev_end - start_sample, clip_buf.shape[0])
                if overlap > 0:
                    fade_out = np.linspace(1.0, 0.0, overlap, dtype=np.float32)
                    fade_in = np.linspace(0.0, 1.0, overlap, dtype=np.float32)
                    track_buf[start_sample : start_sample + overlap] *= fade_out
                    clip_buf = clip_buf.copy()
                    clip_buf[:overlap] *= fade_in
            track_buf[start_sample:end_sample] += clip_buf
            prev_end = max(prev_end, end_sample)

        track_buf = _apply_fx_chain(track_buf, target_sample_rate, track.fx_chain)
        track_buf = _apply_track_automation(track_buf, target_sample_rate, track.automation)
        if abs(track.volume_db) > 0.01:
            track_buf = (track_buf * float(10.0 ** (track.volume_db / 20.0))).astype(np.float32)

        track_buffers[track.track_id] = track_buf
        if track.track_type == "narration":
            narration_bus += track_buf

    # Apply music ducking if configured on music/ambience tracks
    win = max(1, int(target_sample_rate * 0.05))
    pad = np.pad(np.abs(narration_bus), (win // 2, win - 1 - win // 2))
    env = np.convolve(pad, np.ones(win, dtype=np.float32) / float(win), mode="valid")
    speech_active = np.clip((env - 0.015) / 0.05, 0.0, 1.0)

    master_mix = np.zeros(max_end_sample, dtype=np.float32)
    for track, _ in rendered_clips_per_track:
        buf = track_buffers[track.track_id]
        duck_cfg = track.fx_chain.get("ducking") if isinstance(track.fx_chain, dict) else None
        if isinstance(duck_cfg, dict) and duck_cfg.get("enabled", False):
            duck_factor = 10.0 ** (float(duck_cfg.get("ducking_db", -8.0)) / 20.0)
            duck_env = 1.0 - speech_active * (1.0 - duck_factor)
            buf = (buf * duck_env).astype(np.float32)
            track_buffers[track.track_id] = buf
        master_mix += buf

    if leading_silence_ms > 0 or trailing_silence_ms > 0:
        lead = np.zeros(
            int(target_sample_rate * max(0, leading_silence_ms) / 1000.0), dtype=np.float32
        )
        trail = np.zeros(
            int(target_sample_rate * max(0, trailing_silence_ms) / 1000.0), dtype=np.float32
        )
        master_mix = np.concatenate([lead, master_mix, trail])
        for tid in list(track_buffers.keys()):
            track_buffers[tid] = np.concatenate([lead, track_buffers[tid], trail])

    if master_lufs_target is not None and master_mix.size > 0:
        rms = float(np.sqrt(np.mean(master_mix**2) + 1e-12))
        target_rms = 10.0 ** (float(master_lufs_target) / 20.0)
        if rms > 1e-6:
            master_mix = (master_mix * (target_rms / rms)).astype(np.float32)

    peak = float(np.max(np.abs(master_mix))) if master_mix.size > 0 else 0.0
    if peak > 0.95:
        master_mix = (master_mix * (0.95 / peak)).astype(np.float32)

    return master_mix, track_buffers, measure_loudness(master_mix)


def render_composer_project(
    tracks: list[TrackSpec],
    output_path: Path,
    *,
    output_format: str = "wav",
    target_sample_rate: int = 48000,
    leading_silence_ms: int = 0,
    trailing_silence_ms: int = 0,
    master_lufs_target: float | None = None,
    export_scope: str = "full_mix",
    per_track_dir: Path | None = None,
) -> dict[str, Any]:
    fmt = output_format.lower().strip()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise ValueError(f"Unsupported export format '{fmt}'. Use WAV, FLAC, or MP3.")

    master_mix, track_buffers, loudness = render_composer_buffers(
        tracks,
        target_sample_rate=target_sample_rate,
        leading_silence_ms=leading_silence_ms,
        trailing_silence_ms=trailing_silence_ms,
        master_lufs_target=master_lufs_target,
    )

    _write_audio_file(master_mix, output_path, fmt, target_sample_rate)
    duration_seconds = float(master_mix.shape[0]) / float(target_sample_rate)

    per_track_outputs: list[dict[str, Any]] = []
    if export_scope == "per_track" and per_track_dir is not None:
        for track_id, buf in track_buffers.items():
            t_peak = float(np.max(np.abs(buf))) if buf.size > 0 else 0.0
            if t_peak > 0.95:
                buf = (buf * (0.95 / t_peak)).astype(np.float32)
            t_path = per_track_dir / f"track_{track_id}.{fmt}"
            _write_audio_file(buf, t_path, fmt, target_sample_rate)
            per_track_outputs.append(
                {
                    "track_id": track_id,
                    "path": str(t_path),
                    "duration_seconds": round(float(buf.shape[0]) / float(target_sample_rate), 3),
                    "size_bytes": t_path.stat().st_size,
                }
            )

    return {
        "audio_format": fmt,
        "sample_rate": target_sample_rate,
        "duration_seconds": round(duration_seconds, 3),
        "size_bytes": output_path.stat().st_size,
        "loudness_report": loudness,
        "per_track_outputs": per_track_outputs,
    }
