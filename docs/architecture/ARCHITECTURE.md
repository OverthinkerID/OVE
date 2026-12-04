# Architecture — Overthinker Voice Engine (OVE)

## Core Principles

1. **Model-Independent Orchestration:** All TTS and voice cloning calls pass through `Application API -> TTS Orchestrator -> Model Adapter -> Inference Runtime` (`services/inference-worker/adapters/base.py`). UI components never call model-specific code directly.
2. **Local-First Storage:** User data, SQLite database (`ove.db`), voice references, projects, and logs live in `OVE-Data/` by default, with no silent cloud uploads.
3. **Cross-Platform Shared UI:** Both `apps/web` and `apps/desktop` (Tauri 2) consume `@ove/ui`, `@ove/api-client`, `@ove/configuration`, and `@ove/shared-types`.

## Database Entities (15 Tables)

Managed via SQLAlchemy (`database/schemas/models.py`) and Alembic (`database/migrations/`):
- `users`, `workspaces`
- `models`, `model_installations`
- `voice_profiles`, `voice_references`, `voice_consents`
- `projects`, `scripts`, `script_segments`
- `generation_jobs`, `audio_assets`
- `voice_presets`, `pronunciation_rules`, `audit_logs`
