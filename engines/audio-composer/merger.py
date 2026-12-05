from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def merge_wav_files(
    input_paths: list[Path],
    output_path: Path,
    pause_ms: int = 150,
    target_sample_rate: int = 48000,
) -> dict[str, int | float]:
    if not input_paths:
        raise ValueError("No input audio files provided for merging.")

    chunks: list[np.ndarray] = []
    pause_samples = int(target_sample_rate * max(0, pause_ms) / 1000.0)
    silence = np.zeros(pause_samples, dtype=np.float32) if pause_samples > 0 else None

    for idx, path in enumerate(input_paths):
        if not path.exists():
            raise FileNotFoundError(f"Audio segment file missing: {path}")
        data, sr = sf.read(str(path), dtype="float32", always_2d=False)
        mono = np.asarray(data, dtype=np.float32)
        if mono.ndim == 2:
            mono = np.asarray(np.mean(mono, axis=1, dtype=np.float32), dtype=np.float32)
        if sr != target_sample_rate:
            gcd = math.gcd(target_sample_rate, sr)
            mono = resample_poly(mono, target_sample_rate // gcd, sr // gcd).astype(np.float32)
        chunks.append(mono)
        if silence is not None and idx < len(input_paths) - 1:
            chunks.append(silence)

    merged = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    peak = float(np.max(np.abs(merged))) if merged.size > 0 else 0.0
    if peak > 0.95:
        merged = (merged * (0.95 / peak)).astype(np.float32)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_path), merged, target_sample_rate, subtype="PCM_16")

    duration_seconds = float(merged.shape[0]) / float(target_sample_rate)
    return {
        "sample_rate": target_sample_rate,
        "duration_seconds": round(duration_seconds, 3),
        "size_bytes": output_path.stat().st_size,
    }
