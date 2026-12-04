# Overthinker Voice Engine (OVE)

Indonesian-first Neural Text-to-Speech & Voice Cloning Platform.

## Overview

Overthinker Voice Engine (OVE) is a local-first, open-source AI voice synthesis and voice cloning platform designed for Indonesian (`id-ID`) speech production, long-form narration, and multi-model orchestration.

- **Platforms:** Windows, macOS (Tauri 2), and Web (React + TypeScript)
- **Backend:** Python + FastAPI + SQLAlchemy + Alembic + SQLite (optional PostgreSQL for cloud)
- **Architecture:** Model-independent (`Application API -> TTS Orchestrator -> Model Adapter -> Inference Runtime`)
- **Storage Strategy:** Local-first (`OVE-Data/`)

## Current Status

**Phase 01 — Foundation & Architecture**

See `CHANGELOG.md` and `docs/development/DEVELOPMENT.md` for phase status and setup instructions.

## License

MIT License — see `LICENSE`.
