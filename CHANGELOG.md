# Changelog

All notable changes to Overthinker Voice Engine (OVE) are documented in this file.

## [0.1.0] - 2026-12-04 (Phase 01 — Foundation & Architecture)

### Added
- Monorepo structure (`apps/`, `services/`, `engines/`, `packages/`, `database/`, `scripts/`, `tests/`, `docs/`, `docker/`).
- Shared TypeScript packages (`@ove/shared-types`, `@ove/configuration`, `@ove/api-client`, `@ove/ui`).
- FastAPI backend (`services/api`) with versioned `/api/v1` endpoints, structured error handling, request logging, hardware detector, and local-first storage manager.
- SQLAlchemy models and Alembic migrations (`database/`) for all 15 core entities.
- Web application (`apps/web`) and Tauri 2 desktop application (`apps/desktop`) sharing the `@ove/ui` studio interface.
- Automated test suites for API contracts, database persistence across restarts, and frontend rendering.
