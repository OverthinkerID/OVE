from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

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
        return {"peak_dbfs": -120.0, "rms_dbfs": -120.0, "estimated_lufs": -120.0}
    peak = float(np.max(np.abs(samples)))
    rms = float(np.sqrt(np.mean(samples**2) + 1e-12))
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-7)), 2)
    rms_dbfs = round(20.0 * math.log10(max(rms, 1e-7)), 2)
    return {
        "peak_dbfs": peak_dbfs,
        "rms_dbfs": rms_dbfs,
        "estimated_lufs": round(rms_dbfs - 0.691, 2),
    }


def render_composer_project(
    tracks: list[TrackSpec],
    output_path: Path,
    *,
    output_format: str = "wav",
    target_sample_rate: int = 48000,
    leading_silence_ms: int = 0,
    trailing_silence_ms: int = 0,
    master_lufs_target: float | None = None,
) -> dict[str, Any]:
    """
    Shared Audio Composer engine used by both Basic and Advanced modes.
    Renders multitrack clips onto a common 48 kHz timeline, mixes active tracks,
    applies optional mastering target, peak-limits to -1.0 dBFS, and exports.
    """
    fmt = output_format.lower().strip()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise ValueError(f"Unsupported export format '{fmt}'. Use WAV, FLAC, or MP3.")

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

    master_mix = np.zeros(max_end_sample, dtype=np.float32)

    for track, placed in rendered_clips_per_track:
        track_buf = np.zeros(max_end_sample, dtype=np.float32)
        for start_sample, clip_buf in placed:
            end_sample = start_sample + clip_buf.shape[0]
            track_buf[start_sample:end_sample] += clip_buf

        if abs(track.volume_db) > 0.01:
            track_buf *= float(10.0 ** (track.volume_db / 20.0))

        master_mix += track_buf

    if leading_silence_ms > 0 or trailing_silence_ms > 0:
        lead = np.zeros(
            int(target_sample_rate * max(0, leading_silence_ms) / 1000.0), dtype=np.float32
        )
        trail = np.zeros(
            int(target_sample_rate * max(0, trailing_silence_ms) / 1000.0), dtype=np.float32
        )
        master_mix = np.concatenate([lead, master_mix, trail])

    if master_lufs_target is not None and master_mix.size > 0:
        rms = float(np.sqrt(np.mean(master_mix**2) + 1e-12))
        target_rms = 10.0 ** (float(master_lufs_target) / 20.0)
        if rms > 1e-6:
            master_mix = (master_mix * (target_rms / rms)).astype(np.float32)

    peak = float(np.max(np.abs(master_mix))) if master_mix.size > 0 else 0.0
    if peak > 0.95:
        master_mix = (master_mix * (0.95 / peak)).astype(np.float32)

    _write_audio_file(master_mix, output_path, fmt, target_sample_rate)
    loudness = measure_loudness(master_mix)
    duration_seconds = float(master_mix.shape[0]) / float(target_sample_rate)

    return {
        "audio_format": fmt,
        "sample_rate": target_sample_rate,
        "duration_seconds": round(duration_seconds, 3),
        "size_bytes": output_path.stat().st_size,
        "loudness_report": loudness,
    }
