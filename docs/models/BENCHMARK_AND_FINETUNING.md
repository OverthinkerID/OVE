<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/benchmark.svg" width="20" align="absmiddle" /> Benchmark &amp; Fine-Tuning Preparation</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="MODEL_INSTALLATION.md">Model Installation</a> • <a href="../development/INDONESIAN_NLP_GUIDE.md">Indonesian NLP</a></p>

</div>

---

## <img src="../assets/icons/benchmark.svg" width="20" align="absmiddle" /> Indonesian Benchmark Suite

- **Korpus Evaluasi:** `tests/fixtures/indonesian_benchmark_corpus.json`
- **Runner:** `scripts/benchmark/run_benchmark.py`
- **Metrik yang Dikumpulkan:**
  - Akurasi normalisasi teks Bahasa Indonesia (`expected_tokens`)
  - Real-Time Factor (`RTF = inference_seconds / audio_duration_seconds`)
  - Kecepatan ujaran (`chars_per_second`)
  - Kualitas sinyal audio (`sample_rate`, `estimated_snr_db`, `is_clipping`)
  - Kemiripan spektral pembicara (`compute_spectral_similarity`)

## <img src="../assets/icons/security.svg" width="20" align="absmiddle" /> Persiapan Dataset &amp; Leak-Free Splitting

`scripts/benchmark/prepare_dataset.py` memvalidasi manifest JSONL sebelum proses *fine-tuning*:

1. Memastikan setiap `utterance_id` dan `audio_path` bersifat unik.
2. Menegakkan `consent_status == "authorized"`.
3. Memvalidasi keterbacaan audio, batas durasi (`1.0s–30.0s`), dan kelengkapan transkrip Bahasa Indonesia.
4. Menghasilkan pemecahan `train` / `validation` / `test` JSONL deterministik berbasis seed tanpa kebocoran pembicara (*speaker leak-free*).
5. Menghasilkan `training_config.json` yang dapat direproduksi dengan target `openbmb/VoxCPM2` pada `48000 Hz`.
