from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _load(name: str, rel_path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_BENCH = _load("ove_run_benchmark", "scripts/benchmark/run_benchmark.py")
_PREP = _load("ove_prepare_dataset", "scripts/benchmark/prepare_dataset.py")


def _write_wav(path: Path, freq: float = 220.0, duration_s: float = 2.0) -> None:
    sr = 48000
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * freq * t)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), wave, sr, format="WAV", subtype="PCM_16")


def test_benchmark_produces_reproducible_report(tmp_path: Path) -> None:
    ref_wav = tmp_path / "ref.wav"
    _write_wav(ref_wav, freq=220.0, duration_s=2.0)

    def _fake_synth(_text: str) -> dict:
        sr = 48000
        t = np.linspace(0, 1.8, int(sr * 1.8), endpoint=False, dtype=np.float32)
        return {"audio": 0.25 * np.sin(2 * np.pi * 220.0 * t), "sample_rate": sr}

    out_dir = tmp_path / "bench_out"
    report = _BENCH.run_benchmark_suite(
        corpus_path=_REPO_ROOT / "tests" / "fixtures" / "indonesian_benchmark_corpus.json",
        synthesize_fn=_fake_synth,
        output_dir=out_dir,
        reference_wav=ref_wav,
    )
    assert report["corpus_size"] == 4
    assert report["summary"]["normalization_pass_rate"] == 1.0
    assert report["summary"]["clipping_count"] == 0
    assert (out_dir / "benchmark_report.json").exists()
    assert all(item["speaker_similarity"] > 0.9 for item in report["items"])


def test_dataset_validation_leak_free_split_and_reproducible_config(tmp_path: Path) -> None:
    audio_dir = tmp_path / "wavs"
    rows = []
    for i in range(10):
        wav_path = audio_dir / f"utt_{i}.wav"
        _write_wav(wav_path, freq=200.0 + i * 10.0, duration_s=2.0)
        rows.append(
            {
                "utterance_id": f"utt_{i:03d}",
                "speaker_id": f"spk_{i % 2}",
                "audio_path": f"wavs/utt_{i}.wav",
                "transcript": f"Kalimat uji nomor {i}.",
                "language": "id-ID",
                "consent_status": "authorized",
            }
        )

    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    entries = _PREP.validate_dataset_manifest(manifest, dataset_root=tmp_path)
    assert len(entries) == 10

    splits_a = _PREP.split_dataset_leak_free(entries, seed=42)
    splits_b = _PREP.split_dataset_leak_free(entries, seed=42)

    ids_train = {e.utterance_id for e in splits_a["train"]}
    ids_val = {e.utterance_id for e in splits_a["validation"]}
    ids_test = {e.utterance_id for e in splits_a["test"]}
    assert ids_train.isdisjoint(ids_val)
    assert ids_train.isdisjoint(ids_test)
    assert ids_val.isdisjoint(ids_test)
    assert len(ids_train) + len(ids_val) + len(ids_test) == 10

    # Reproducibility check
    assert [e.utterance_id for e in splits_a["train"]] == [
        e.utterance_id for e in splits_b["train"]
    ]

    cfg = _PREP.generate_training_config(tmp_path / "train_out", splits_a, seed=42)
    assert cfg["seed"] == 42
    assert cfg["sample_rate"] == 48000
    assert (tmp_path / "train_out" / "training_config.json").exists()

    # Bad entry rejection: unauthorized consent
    bad_manifest = tmp_path / "bad.jsonl"
    bad_row = dict(rows[0], consent_status="unauthorized")
    bad_manifest.write_text(json.dumps(bad_row) + "\n", encoding="utf-8")
    try:
        _PREP.validate_dataset_manifest(bad_manifest, dataset_root=tmp_path)
        raise AssertionError("Expected DatasetValidationError for unauthorized consent")
    except _PREP.DatasetValidationError as exc:
        assert "authorized" in str(exc)
