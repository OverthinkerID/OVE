from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

SUPPORTED_EXPORT_FORMATS = {"wav", "flac", "mp3"}


def process_and_export_audio(
    source_path: Path,
    output_path: Path,
    output_format: str = "wav",
    trim_start_ms: int = 0,
    trim_end_ms: int | None = None,
    gain_db: float = 0.0,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
    leading_silence_ms: int = 0,
    trailing_silence_ms: int = 0,
    normalize_loudness: bool = False,
    target_lufs: float = -16.0,
    embed_provenance: bool = True,
    target_sample_rate: int = 48000,
) -> dict[str, int | float | str]:
    fmt = output_format.lower().strip()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise ValueError(f"Unsupported export format '{fmt}'. Use WAV, FLAC, or MP3.")

    if not source_path.exists():
        raise FileNotFoundError(f"Source audio not found: {source_path}")

    data, sr = sf.read(str(source_path), dtype="float32", always_2d=False)
    mono = np.asarray(data, dtype=np.float32)
    if mono.ndim == 2:
        mono = np.asarray(np.mean(mono, axis=1, dtype=np.float32), dtype=np.float32)

    if sr != target_sample_rate:
        gcd = math.gcd(target_sample_rate, sr)
        mono = resample_poly(mono, target_sample_rate // gcd, sr // gcd).astype(np.float32)

    # 1. Non-destructive trim
    start_sample = max(0, int(target_sample_rate * max(0, trim_start_ms) / 1000.0))
    end_sample = (
        min(mono.shape[0], int(target_sample_rate * trim_end_ms / 1000.0))
        if trim_end_ms is not None and trim_end_ms > 0
        else mono.shape[0]
    )
    if end_sample <= start_sample:
        raise ValueError("Trim range results in empty audio.")
    mono = mono[start_sample:end_sample].copy()

    # 2. Volume adjustment (dB)
    if abs(gain_db) > 0.01:
        linear_gain = 10.0 ** (gain_db / 20.0)
        mono = (mono * linear_gain).astype(np.float32)

    # 3. Loudness normalization (RMS/LUFS approximation target, peak-limited to -1.0 dBFS)
    if normalize_loudness and mono.size > 0:
        rms = float(np.sqrt(np.mean(mono**2) + 1e-12))
        target_rms = 10.0 ** (float(target_lufs) / 20.0)
        if rms > 1e-6:
            mono = (mono * (target_rms / rms)).astype(np.float32)

    # 4. Fade in / Fade out
    if fade_in_ms > 0 and mono.size > 0:
        fi_samples = min(mono.shape[0], int(target_sample_rate * fade_in_ms / 1000.0))
        if fi_samples > 0:
            mono[:fi_samples] *= np.linspace(0.0, 1.0, fi_samples, dtype=np.float32)

    if fade_out_ms > 0 and mono.size > 0:
        fo_samples = min(mono.shape[0], int(target_sample_rate * fade_out_ms / 1000.0))
        if fo_samples > 0:
            mono[-fo_samples:] *= np.linspace(1.0, 0.0, fo_samples, dtype=np.float32)

    # 5. Leading / trailing silence insertion
    parts: list[np.ndarray] = []
    if leading_silence_ms > 0:
        parts.append(
            np.zeros(int(target_sample_rate * leading_silence_ms / 1000.0), dtype=np.float32)
        )
    parts.append(mono)
    if trailing_silence_ms > 0:
        parts.append(
            np.zeros(int(target_sample_rate * trailing_silence_ms / 1000.0), dtype=np.float32)
        )
    mono = np.concatenate(parts) if len(parts) > 1 else parts[0]

    # 6. Peak limiter at -1.0 dBFS (~0.891) to prevent clipping
    peak = float(np.max(np.abs(mono))) if mono.size > 0 else 0.0
    if peak > 0.95:
        mono = (mono * (0.95 / peak)).astype(np.float32)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "wav":
        with sf.SoundFile(
            str(output_path),
            mode="w",
            samplerate=target_sample_rate,
            channels=1,
            format="WAV",
            subtype="PCM_16",
        ) as wav_out:
            wav_out.title = "Overthinker Voice Engine Export"
            wav_out.artist = "Overthinker Studio"
            wav_out.comment = "Synthesized locally by OVE (48 kHz)"
            wav_out.write(mono)
    elif fmt == "flac":
        with sf.SoundFile(
            str(output_path), mode="w", samplerate=target_sample_rate, channels=1, format="FLAC"
        ) as flac_out:
            flac_out.title = "Overthinker Voice Engine Export"
            flac_out.artist = "Overthinker Studio"
            flac_out.comment = "Synthesized locally by OVE (48 kHz)"
            flac_out.write(mono)
    else:
        sf.write(str(output_path), mono, target_sample_rate, format="MP3")

    duration_seconds = float(mono.shape[0]) / float(target_sample_rate)
    if embed_provenance:
        prov_path = output_path.with_suffix(output_path.suffix + ".provenance.json")
        prov_path.write_text(
            json.dumps(
                {
                    "generator": "Overthinker Voice Engine",
                    "audio_format": fmt,
                    "sample_rate": target_sample_rate,
                    "target_lufs": target_lufs if normalize_loudness else None,
                    "exported_at": datetime.now(UTC).isoformat(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    return {
        "audio_format": fmt,
        "sample_rate": target_sample_rate,
        "duration_seconds": round(duration_seconds, 3),
        "size_bytes": output_path.stat().st_size,
    }
