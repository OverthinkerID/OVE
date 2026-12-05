# Benchmark & Fine-Tuning Preparation Guide

## Indonesian Benchmark Suite

- **Corpus:** `tests/fixtures/indonesian_benchmark_corpus.json`
- **Runner:** `scripts/benchmark/run_benchmark.py`
- **Metrics Collected:**
  - Normalization accuracy (`expected_tokens` verification)
  - Real-time factor (`RTF = inference_seconds / audio_duration_seconds`)
  - Speech speed (`chars_per_second`)
  - Audio quality (`sample_rate`, `estimated_snr_db`, `is_clipping`)
  - Spectral speaker similarity (`compute_spectral_similarity`)

## Dataset Preparation & Leak-Free Splitting

`scripts/benchmark/prepare_dataset.py` validates JSONL manifests before any training:

1. Verifies every `utterance_id` and `audio_path` is unique.
2. Enforces `consent_status == "authorized"`.
3. Validates audio readability, duration bounds (`1.0s–30.0s`), and non-empty Indonesian transcripts.
4. Produces deterministic seeded `train` / `validation` / `test` JSONL splits with zero leakage.
5. Generates a reproducible `training_config.json` targeting `openbmb/VoxCPM2` at `48000 Hz`.
