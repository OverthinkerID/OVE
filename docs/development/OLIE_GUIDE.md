# OLIE — Overthinker Language Intelligence Engine

**OLIE (Overthinker Language Intelligence Engine)** adalah engine pemrosesan dan pemahaman bahasa resmi di dalam **Overthinker Voice Engine (OVE)**. Bahasa Indonesia (`id-ID`) menjadi **Indonesian Language Pack** pertama dan prioritas utama, dengan **Language Core** yang terpisah agar siap diperluas ke **English Language Pack** dan bahasa lainnya tanpa membangun ulang inti engine.

## Arsitektur Inti

- **OLIE Language Core (`engines/olie/core/`):**
  - `contracts.py`: Kontrak data berversi (`OLIEOutputContract` v1.0, `processing_version="0.4.0"`).
  - `language_pack.py`: Protokol `LanguagePack` & `LanguagePackRegistry`.
  - `pipeline.py`: Orkestrator `run_olie_pipeline` yang model-agnostic.
  - `text_cleaner.py` (ENGINE 01): Pembersihan teks mode `conservative`/`standard` + deteksi URL, email, emoji, dan artefak copy-paste.
  - `segmentation.py` (ENGINE 03): Segmentasi paragraf, kalimat, klausa berantai + perlindungan frasa nama multi-kata.
  - `context.py` (ENGINE 05): Disambiguasi homograf berlapis dengan *low-confidence abstinence*.
  - `dictionary.py` (ENGINE 06): Kamus pelafalan global & override per proyek.
  - `mixed_language.py` (ENGINE 07): Penanganan bahasa campuran + pengaturan bahasa per kata (`language_overrides`).
  - `prosody.py` (ENGINE 09): Perencanaan prosodi & adapter kapabilitas TTS yang jujur.
  - `long_form.py` (ENGINE 10): Konsistensi narasi panjang lintas segmen & identifikasi segmen terdampak.
  - `evaluation.py` (ENGINE 12): Evaluasi dataset benchmark & umpan balik pengguna.
- **Language Packs (`engines/olie/packs/`):**
  - `indonesian/` (**Indonesian Language Pack `id-ID` — Aktif**): Normalisasi kontekstual (ENGINE 02), G2P Indonesia termasuk diftong/digraf/*e pepet & taling*/*glottal stop* (ENGINE 04), Style Engine 9 gaya (ENGINE 08), dan Regional Profiles (ENGINE 11).
  - `english/` (**English Language Pack `en-US` — Planned**): Kerangka ekstensi masa depan.

## Endpoint API Resmi (`/api/v1/olie/*`)

- `GET /api/v1/olie/languages`
- `GET /api/v1/olie/profiles`
- `GET /api/v1/olie/regional-profiles`
- `POST /api/v1/olie/normalize`
- `POST /api/v1/olie/inspect`
- `POST /api/v1/olie/g2p`
- `POST /api/v1/olie/style/detect`
- `POST /api/v1/olie/scripts/{script_id}/consistency`
- `POST /api/v1/olie/scripts/{script_id}/affected-segments`
- `POST /api/v1/olie/evaluation/run`
- `POST /api/v1/olie/feedback`
- Alias lama `/api/v1/nlp/*` tetap dipertahankan untuk kompatibilitas mundur.

## Benchmark Dataset (2.500 Kasus)

Dataset evaluasi internal tersedia di `tests/fixtures/olie_eval_2500.json` (2.500 kasus lintas 8 kategori) dan dapat dijalankan via `POST /api/v1/olie/evaluation/run?dataset=2500`.
