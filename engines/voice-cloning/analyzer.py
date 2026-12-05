from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt, resample_poly

SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3"}
MIN_DURATION_SECONDS = 1.5
MAX_DURATION_SECONDS = 120.0


class AudioValidationError(ValueError):
    """Raised when an uploaded audio file fails format, readability, or duration checks."""


@dataclass(frozen=True)
class AudioAnalysisResult:
    audio_format: str
    sample_rate: int
    channels: int
    duration_seconds: float
    peak_amplitude: float
    clipped_sample_ratio: float
    is_clipping: bool
    noise_floor_dbfs: float
    speech_rms_dbfs: float
    estimated_snr_db: float
    silence_ratio: float
    quality_score: float
    readiness: str
    warnings: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _to_mono(samples: np.ndarray) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32)
    if arr.ndim == 2:
        return np.asarray(np.mean(arr, axis=1), dtype=np.float32)
    return arr


def _dbfs(rms: float) -> float:
    return 20.0 * math.log10(max(rms, 1e-7))


def analyze_audio_file(
    file_path: Path, original_filename: str | None = None
) -> AudioAnalysisResult:
    ext = Path(original_filename or file_path.name).suffix.lower()
    if ext not in SUPPORTED_AUDIO_EXTENSIONS:
        raise AudioValidationError(
            f"Unsupported audio format '{ext}'. Supported formats: WAV, FLAC, MP3."
        )

    if not file_path.exists() or file_path.stat().st_size == 0:
        raise AudioValidationError("Uploaded audio file is empty.")

    try:
        info = sf.info(str(file_path))
        data, sample_rate = sf.read(str(file_path), dtype="float32", always_2d=False)
    except Exception as exc:
        raise AudioValidationError(f"Unable to decode audio file: {exc}") from exc

    mono = _to_mono(data)
    if mono.size == 0 or sample_rate <= 0:
        raise AudioValidationError("Audio file contains no valid samples.")

    duration_seconds = float(mono.shape[0]) / float(sample_rate)
    if duration_seconds < MIN_DURATION_SECONDS:
        raise AudioValidationError(
            f"Recording is too short ({duration_seconds:.2f}s). Minimum is {MIN_DURATION_SECONDS}s."
        )
    if duration_seconds > MAX_DURATION_SECONDS:
        raise AudioValidationError(
            f"Recording is too long ({duration_seconds:.1f}s). Maximum is {MAX_DURATION_SECONDS}s."
        )

    abs_mono = np.abs(mono)
    peak_amplitude = float(np.max(abs_mono))
    clipped_count = int(np.sum(abs_mono >= 0.99))
    clipped_ratio = float(clipped_count) / float(mono.size)
    is_clipping = clipped_ratio > 0.001

    frame_len = max(1, int(sample_rate * 0.02))  # 20ms frames
    num_frames = max(1, mono.size // frame_len)
    trimmed = mono[: num_frames * frame_len].reshape(num_frames, frame_len)
    frame_rms = np.sqrt(np.mean(trimmed**2, axis=1) + 1e-12)
    frame_dbfs = 20.0 * np.log10(np.maximum(frame_rms, 1e-7))

    noise_floor_dbfs = float(np.percentile(frame_dbfs, 10))
    speech_rms_dbfs = float(np.percentile(frame_dbfs, 90))
    estimated_snr_db = max(0.0, speech_rms_dbfs - noise_floor_dbfs)
    silence_ratio = float(np.mean(frame_dbfs < -40.0))

    warnings: list[str] = []
    if duration_seconds < 5.0:
        warnings.append("Reference clip is under 5 seconds; 5–20 seconds yields better similarity.")
    if is_clipping:
        warnings.append("Audio clipping detected (peak near 0 dBFS); re-record at lower gain.")
    if estimated_snr_db < 15.0:
        warnings.append("High background noise detected (SNR < 15 dB); cleaner audio recommended.")
    if silence_ratio > 0.6:
        warnings.append("Over 60% of the recording is silence.")

    # Compute deterministic 0-100 quality score for voice cloning suitability
    score = 100.0
    if duration_seconds < 5.0:
        score -= (5.0 - duration_seconds) * 5.0
    if is_clipping:
        score -= min(35.0, clipped_ratio * 2000.0 + 15.0)
    if estimated_snr_db < 25.0:
        score -= min(35.0, (25.0 - estimated_snr_db) * 1.8)
    if silence_ratio > 0.35:
        score -= min(20.0, (silence_ratio - 0.35) * 40.0)
    quality_score = round(max(0.0, min(100.0, score)), 1)

    if quality_score >= 85.0:
        readiness = "excellent"
    elif quality_score >= 70.0:
        readiness = "good"
    elif quality_score >= 50.0:
        readiness = "acceptable"
    else:
        readiness = "poor"

    return AudioAnalysisResult(
        audio_format=ext.lstrip("."),
        sample_rate=int(sample_rate),
        channels=int(info.channels),
        duration_seconds=round(duration_seconds, 3),
        peak_amplitude=round(peak_amplitude, 4),
        clipped_sample_ratio=round(clipped_ratio, 6),
        is_clipping=is_clipping,
        noise_floor_dbfs=round(noise_floor_dbfs, 2),
        speech_rms_dbfs=round(speech_rms_dbfs, 2),
        estimated_snr_db=round(estimated_snr_db, 2),
        silence_ratio=round(silence_ratio, 3),
        quality_score=quality_score,
        readiness=readiness,
        warnings=warnings,
    )


def prepare_reference_audio(
    source_path: Path,
    dest_wav_path: Path,
    target_sample_rate: int = 16000,
    enhance: bool = False,
) -> dict[str, float | int]:
    data, sample_rate = sf.read(str(source_path), dtype="float32", always_2d=False)
    mono = _to_mono(data)

    # Remove DC offset before filtering/normalization
    if mono.size > 0:
        mono = (mono - float(np.mean(mono))).astype(np.float32)

    if enhance and mono.size > 32 and sample_rate > 400:
        b, a = butter(2, 80.0 / (sample_rate / 2.0), btype="highpass")
        mono = np.asarray(filtfilt(b, a, mono), dtype=np.float32)
        gate_threshold = 10.0 ** (-48.0 / 20.0)
        mono = np.where(np.abs(mono) < gate_threshold, mono * 0.2, mono).astype(np.float32)

    # Trim excessive leading/trailing silence (< -45 dBFS) while preserving 100ms padding
    abs_mono = np.abs(mono)
    threshold = 10.0 ** (-45.0 / 20.0)
    non_silent = np.where(abs_mono > threshold)[0]
    if non_silent.size > 0:
        pad = int(sample_rate * 0.1)
        start = max(0, int(non_silent[0]) - pad)
        end = min(mono.size, int(non_silent[-1]) + pad)
        mono = mono[start:end]

    # Peak normalize to -1.0 dBFS (~0.891)
    peak = float(np.max(np.abs(mono)))
    if peak > 1e-6:
        target_peak = 10.0 ** (-1.0 / 20.0)
        mono = mono * (target_peak / peak)

    if sample_rate != target_sample_rate:
        gcd = math.gcd(target_sample_rate, sample_rate)
        up = target_sample_rate // gcd
        down = sample_rate // gcd
        mono = resample_poly(mono, up, down).astype(np.float32)

    dest_wav_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dest_wav_path), mono, target_sample_rate, subtype="PCM_16")
    duration = float(mono.shape[0]) / float(target_sample_rate)
    return {
        "sample_rate": target_sample_rate,
        "duration_seconds": round(duration, 3),
    }
