# Changelog

All notable changes to Overthinker Voice Engine (OVE) are documented in this file.

## [0.1.0] - 2026-12-05 (Phases 01–12 Complete)

### Added
- **Phase 01 — Foundation & Architecture:** Monorepo (`apps/`, `services/`, `engines/`, `packages/`, `database/`, `scripts/`, `tests/`, `docs/`, `docker/`), 15-table SQLAlchemy + Alembic schema, FastAPI `/api/v1` contracts, React + Vite + Tauri 2 studio shell.
- **Phase 02 — Model Runtime:** `VoxCPM2Adapter` (`openbmb/VoxCPM2`, Apache-2.0, 48 kHz), `ModelDownloader`, `ModelRegistry`, `InferenceManager`, hardware detection, and `EnginesPage` / `TextToSpeechPage`.
- **Phase 03 — Voice Cloning Core:** Audio quality analyzer (SNR, clipping, silence), 16 kHz PCM reference preparation, mandatory speaker consent enforcement, and `VoiceCloningPage`.
- **Phase 04 — Voice Library:** Search/language/category filtering, metadata editing, model compatibility checks, preview playback, and clean deletion.
- **Phase 05 — Indonesian NLP Engine:** Numbers, `Rp` currency, dates, `WIB/WITA/WIT` times, abbreviations, acronyms, context-aware guards, and custom SQLite pronunciation rules.
- **Phase 06 — Voice Direction Engine:** 12 delivery styles, native vs. DSP capability planner (SciPy STFT phase vocoder + peak limiter), and seeded/custom presets.
- **Phase 07 — Long-Form Narration Engine:** Multi-segment script splitting, per-segment generation/regeneration, recovery, and 48 kHz merging.
- **Phase 08 — Audio Production Studio:** WaveSurfer.js waveform viewer, non-destructive trim/gain/fade/silence/loudness editing, merging, and WAV/FLAC/MP3 export.
- **Phase 09 — Hybrid Infrastructure:** Local-first privacy router, optional cloud GPU execution with retries/fallback, and job cancel/retry controls.
- **Phase 10 — Model Benchmark & Fine-Tuning Preparation:** Indonesian benchmark corpus, `run_benchmark.py`, and leak-free `prepare_dataset.py`.
- **Phase 11 — Security, Privacy & Hardening:** Path traversal guards, filename sanitization, upload size limits, HTTPS cloud URL validation, consent revocation enforcement, security headers, and audit log endpoint.
- **Phase 12 — Testing, QA & Release:** End-to-end integration test suite, `scripts/release/verify_release.sh`, updated CI workflow, and release documentation.
