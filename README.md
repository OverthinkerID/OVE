# Overthinker Voice Engine (OVE)

Indonesian-first Neural Text-to-Speech & Voice Cloning Platform.

## Overview

Overthinker Voice Engine (OVE) is a local-first, open-source AI voice synthesis and voice cloning platform designed for Indonesian (`id-ID`) speech production, voice cloning, long-form narration, and multi-model orchestration.

- **Platforms:** Windows, macOS (Tauri 2), and Web (React + TypeScript + Tailwind CSS)
- **Backend:** Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic + SQLite
- **AI Runtime:** PyTorch + Model Adapter architecture (`VoxCPM 2` baseline, Apache-2.0)
- **Architecture:** `Application API -> TTS Orchestrator -> Model Adapter -> Inference Runtime`
- **Storage Strategy:** Local-first (`OVE-Data/`) with explicit opt-in optional cloud GPU routing

## Core Capabilities

- **Voice Cloning & Library:** Audio quality analysis (SNR, clipping, silence ratio), 16 kHz PCM reference preparation, explicit speaker consent tracking/revocation, search/filtering, and compatibility checks.
- **Indonesian NLP Engine:** Deterministic normalization for numbers, `Rp` currency, dates, `WIB/WITA/WIT` times, abbreviations, acronyms, context-aware guards (phone numbers, NIK/NIP, decimals), and custom SQLite pronunciation dictionaries.
- **Voice Direction & Long-Form Narration:** 12 delivery styles, SciPy STFT phase-vocoder pacing & pause DSP, seeded & custom presets, multi-segment script splitting, per-segment regeneration, recovery, and 48 kHz merging.
- **Audio Production Studio:** WaveSurfer.js waveform editor, non-destructive trim/gain/fade/silence/loudness normalization, multi-track merge, and WAV/FLAC/MP3 export.
- **Security & Privacy:** Local-only default, path traversal guards, upload sanitization & size limits, HTTPS enforcement for remote cloud endpoints, and SQLite audit logs.

## Current Status

**Phase 12 — Testing, QA & Release (v0.1.0)**

See `CHANGELOG.md`, `SECURITY.md`, and `docs/models/BENCHMARK_AND_FINETUNING.md` for details.

## Verification

Run the release verification script:

```bash
bash scripts/release/verify_release.sh
```

## License

MIT License — see `LICENSE`.
