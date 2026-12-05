from __future__ import annotations

import importlib.util
import json
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_NORM = _load_module(
    "ove_id_normalizer", _REPO_ROOT / "engines" / "indonesian-nlp" / "normalizer.py"
)
_ANALYZER = _load_module(
    "ove_voice_analyzer", _REPO_ROOT / "engines" / "voice-cloning" / "analyzer.py"
)


@dataclass(frozen=True)
class BenchmarkItemResult:
    item_id: str
    category: str
    normalized_text: str
    normalization_passed: bool
    inference_seconds: float
    audio_duration_seconds: float
    rtf: float
    chars_per_second: float
    sample_rate: int
    estimated_snr_db: float
    is_clipping: bool
    speaker_similarity: float | None = None


def compute_spectral_similarity(ref_path: Path, gen_path: Path) -> float:
    """Compute deterministic log-magnitude spectral cosine similarity in [0.0, 1.0]."""
    ref_data, _ = sf.read(str(ref_path), dtype="float32", always_2d=False)
    gen_data, _ = sf.read(str(gen_path), dtype="float32", always_2d=False)

    ref_mono = np.mean(ref_data, axis=1) if ref_data.ndim == 2 else np.asarray(ref_data)
    gen_mono = np.mean(gen_data, axis=1) if gen_data.ndim == 2 else np.asarray(gen_data)

    n_fft = 1024
    if ref_mono.size < n_fft:
        ref_mono = np.pad(ref_mono, (0, n_fft - ref_mono.size))
    if gen_mono.size < n_fft:
        gen_mono = np.pad(gen_mono, (0, n_fft - gen_mono.size))

    def _avg_spectrum(arr: np.ndarray) -> np.ndarray:
        hop = 512
        frames = [
            np.abs(np.fft.rfft(arr[i : i + n_fft] * np.hanning(n_fft)))
            for i in range(0, max(1, arr.size - n_fft + 1), hop)
        ]
        return np.asarray(np.log1p(np.mean(frames, axis=0)), dtype=np.float32)

    vec_a = _avg_spectrum(ref_mono)
    vec_b = _avg_spectrum(gen_mono)
    denom = float(np.linalg.norm(vec_a) * np.linalg.norm(vec_b))
    if denom <= 1e-9:
        return 0.0
    score = float(np.dot(vec_a, vec_b) / denom)
    return round(max(0.0, min(1.0, score)), 4)


def run_benchmark_suite(
    corpus_path: Path,
    synthesize_fn: Any,
    output_dir: Path,
    reference_wav: Path | None = None,
    model_slug: str = "voxcpm-2",
) -> dict[str, Any]:
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    audio_dir = output_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    results: list[BenchmarkItemResult] = []
    for entry in corpus:
        item_id = str(entry["id"])
        raw_text = str(entry["text"])
        expected_tokens = [str(t) for t in entry.get("expected_tokens", [])]

        norm = _NORM.normalize_indonesian_text(raw_text)
        norm_ok = all(tok in norm.normalized_text for tok in expected_tokens)

        t0 = time.perf_counter()
        synth = synthesize_fn(norm.normalized_text)
        elapsed = max(1e-4, time.perf_counter() - t0)

        wav_path = audio_dir / f"{item_id}.wav"
        audio = np.asarray(synth["audio"], dtype=np.float32)
        sr = int(synth["sample_rate"])
        sf.write(str(wav_path), audio, sr, subtype="PCM_16")

        analysis = _ANALYZER.analyze_audio_file(wav_path)
        duration = max(1e-4, analysis.duration_seconds)
        rtf = round(elapsed / duration, 4)
        cps = round(len(norm.normalized_text) / duration, 2)

        sim = (
            compute_spectral_similarity(reference_wav, wav_path)
            if reference_wav and reference_wav.exists()
            else None
        )

        results.append(
            BenchmarkItemResult(
                item_id=item_id,
                category=str(entry.get("category", "general")),
                normalized_text=norm.normalized_text,
                normalization_passed=norm_ok,
                inference_seconds=round(elapsed, 4),
                audio_duration_seconds=analysis.duration_seconds,
                rtf=rtf,
                chars_per_second=cps,
                sample_rate=analysis.sample_rate,
                estimated_snr_db=analysis.estimated_snr_db,
                is_clipping=analysis.is_clipping,
                speaker_similarity=sim,
            )
        )

    avg_rtf = round(sum(r.rtf for r in results) / max(1, len(results)), 4)
    norm_pass_rate = round(
        sum(1 for r in results if r.normalization_passed) / max(1, len(results)), 4
    )

    report = {
        "model_slug": model_slug,
        "generated_at": datetime.now(UTC).isoformat(),
        "corpus_size": len(results),
        "summary": {
            "average_rtf": avg_rtf,
            "normalization_pass_rate": norm_pass_rate,
            "clipping_count": sum(1 for r in results if r.is_clipping),
        },
        "items": [asdict(r) for r in results],
    }

    (output_dir / "benchmark_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report
