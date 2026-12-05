from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, stft


@dataclass(frozen=True)
class IdentityEvaluationResult:
    similarity_score: float
    spectral_similarity: float
    pitch_proximity: float
    verdict: str
    details: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _load_mono_16k(path: Path) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32", always_2d=False)
    arr = np.asarray(data, dtype=np.float32)
    if arr.ndim == 2:
        arr = np.asarray(np.mean(arr, axis=1), dtype=np.float32)
    if arr.size == 0 or sr <= 0:
        raise ValueError(f"Audio file '{path}' has no valid samples.")
    if sr != 16000:
        gcd = math.gcd(16000, sr)
        arr = resample_poly(arr, 16000 // gcd, sr // gcd).astype(np.float32)
    peak = float(np.max(np.abs(arr)))
    if peak > 1e-6:
        arr = arr / peak
    return arr


def _log_spectral_envelope(samples: np.ndarray, sr: int = 16000, n_bands: int = 24) -> np.ndarray:
    nperseg = min(512, max(64, samples.size))
    freqs, _times, zxx = stft(samples, fs=sr, nperseg=nperseg, noverlap=nperseg // 2)
    mag = np.abs(zxx)
    # Focus on speech band 80 Hz - 7600 Hz
    mask = (freqs >= 80.0) & (freqs <= 7600.0)
    if not np.any(mask):
        mask = np.ones_like(freqs, dtype=bool)
    band_mag = mag[mask, :]
    mean_spec = np.mean(band_mag, axis=1) + 1e-7
    log_spec = np.log10(mean_spec)
    # Pool into n_bands
    splits = np.array_split(log_spec, min(n_bands, log_spec.size))
    pooled = np.array([float(np.mean(s)) for s in splits], dtype=np.float32)
    pooled = pooled - float(np.mean(pooled))
    norm = float(np.linalg.norm(pooled))
    return pooled / max(norm, 1e-7)


def _estimate_median_f0(samples: np.ndarray, sr: int = 16000) -> float:
    frame_len = int(sr * 0.04)  # 40ms
    hop = int(sr * 0.02)
    min_lag = int(sr / 400.0)  # 400 Hz
    max_lag = int(sr / 65.0)  # 65 Hz
    f0s: list[float] = []
    for start in range(0, max(1, samples.size - frame_len), hop):
        frame = samples[start : start + frame_len]
        if frame.size < max_lag + 2:
            continue
        rms = float(np.sqrt(np.mean(frame**2)))
        if rms < 0.03:
            continue
        frame = frame - float(np.mean(frame))
        corr = np.correlate(frame, frame, mode="full")[frame.size - 1 :]
        if corr[0] <= 1e-8:
            continue
        window = corr[min_lag : min(max_lag, corr.size)]
        if window.size == 0:
            continue
        best_lag = int(np.argmax(window)) + min_lag
        if corr[best_lag] / corr[0] > 0.3:
            f0s.append(float(sr) / float(best_lag))
    if not f0s:
        return 0.0
    return float(np.median(f0s))


def evaluate_speaker_identity(
    reference_path: Path,
    candidate_path: Path,
) -> IdentityEvaluationResult:
    """Compare speaker acoustic identity between reference audio and synthesized audio."""
    ref = _load_mono_16k(reference_path)
    cand = _load_mono_16k(candidate_path)

    ref_env = _log_spectral_envelope(ref)
    cand_env = _log_spectral_envelope(cand)
    n = min(ref_env.size, cand_env.size)
    cos_sim = float(np.dot(ref_env[:n], cand_env[:n]))
    spectral_similarity = round(max(0.0, min(1.0, (cos_sim + 1.0) / 2.0)), 4)

    ref_f0 = _estimate_median_f0(ref)
    cand_f0 = _estimate_median_f0(cand)
    if ref_f0 > 0.0 and cand_f0 > 0.0:
        semitone_diff = abs(12.0 * math.log2(cand_f0 / ref_f0))
        pitch_proximity = round(max(0.0, min(1.0, 1.0 - semitone_diff / 12.0)), 4)
    else:
        semitone_diff = 0.0
        pitch_proximity = 0.5

    similarity_score = round(0.65 * spectral_similarity + 0.35 * pitch_proximity, 4)

    if similarity_score >= 0.80:
        verdict = "high_similarity"
    elif similarity_score >= 0.60:
        verdict = "moderate_similarity"
    else:
        verdict = "low_similarity"

    return IdentityEvaluationResult(
        similarity_score=similarity_score,
        spectral_similarity=spectral_similarity,
        pitch_proximity=pitch_proximity,
        verdict=verdict,
        details={
            "reference_f0_hz": round(ref_f0, 2),
            "candidate_f0_hz": round(cand_f0, 2),
            "f0_semitone_diff": round(semitone_diff, 2),
        },
    )
