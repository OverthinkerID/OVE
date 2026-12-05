# Changelog

All notable changes to Overthinker Voice Engine (OVE) are documented in this file.

## [0.1.0] - 2026-12-05

### Added
- **Overthinker Studio Brand & Icon System:** Official `OVE` SVG monogram (`docs/assets/ove-logo.svg`, `docs/assets/ove-icon.svg`), standalone variant, and 13 custom module SVG icons (`docs/assets/icons/*.svg`) documented in [`docs/assets/BRAND_AND_ICONS.md`](docs/assets/BRAND_AND_ICONS.md).
- **Two-Page GitHub Pages Portal:**
  - `docs/index.html` — Overthinker Studio landing page with **GSAP + ScrollTrigger**, Overthinker Reels pill dropdown menus, interactive Indonesian NLP + equalizer preview, and `Reels` controls.
  - `docs/studio.html` — Cloud Studio Portal with live Markdown documentation renderer, heading Table of Contents (TOC), session Bearer token persistence, WebSocket job monitor with HTTP polling fallback, and Overthinker Reels waveform audio player.
- **Overthinker Reels Shared UI Controls (`packages/ui/src/components/ReelsControls.tsx`):** Custom `ReelsSelect`, `ReelsToggle`, `ReelsSlider`, and `ReelsAudioPlayer` adopted across Web Studio and Tauri 2 Desktop.
- **Studio UX & Productivity Enhancements:** Centralized `ToastProvider`, proportional `SkeletonGrid` loaders, breadcrumb navigation, persistent TTS history (`localStorage`), NLP token diff highlighting, browser microphone recorder + drag-and-drop cloning, WaveSurfer playhead trim markers (`Mark Start` / `Mark End`), dictionary live tester + pagination, and 1-click `.zip` workspace backup.
- **Desktop Tauri 2 Packaging & CI:** Application icon set (`apps/desktop/src-tauri/icons/` for macOS `.icns`, Windows `.ico`, and PNGs), sidecar auto-start + topbar toggle, and `.github/workflows/desktop-release.yml` for macOS and Windows builds.
- **Phases 01–12 Core Platform:**
  - Monorepo (`apps/`, `services/`, `engines/`, `packages/`, `database/`, `scripts/`, `tests/`, `docs/`, `docker/`), 15-table SQLAlchemy + Alembic schema, and FastAPI `/api/v1` contracts.
  - `VoxCPM2Adapter` (`openbmb/VoxCPM2`, Apache-2.0, 48 kHz), `ModelDownloader`, `ModelRegistry`, `InferenceManager`, and hardware detection.
  - Voice Cloning with audio quality analysis (SNR, clipping, silence ratio), 16 kHz PCM reference preparation, and mandatory speaker consent enforcement/revocation.
  - Indonesian NLP Engine (`id-ID`) for numbers, `Rp` currency, dates, `WIB/WITA/WIT` times, abbreviations, acronyms, context-aware guards, risk analyzer, and custom SQLite pronunciation dictionary.
  - Voice Direction Engine (12 delivery styles, SciPy STFT phase vocoder, peak limiter, system & custom presets).
  - Long-Form Narration Studio (Markdown/CSV import, per-segment generation/regeneration, failure recovery, 48 kHz merge, `.srt`/`.vtt` export).
  - Audio Production Studio (WaveSurfer.js viewer, non-destructive trim/gain/fade/loudness editing, multi-track merge, WAV/FLAC/MP3 export).
  - Hybrid Local-First + Optional Cloud GPU routing, security hardening (path traversal guards, upload limits, HTTPS validation, audit logs), benchmark/dataset scripts, and `verify_release.sh` QA gate.

### Fixed
- Resolved Tauri 2 `RunEvent::Exit` Rust lifetime borrow error (`E0597`) and workspace root / `.venv` Python resolution in `apps/desktop/src-tauri/src/lib.rs`.
- Wired `ove-icon.svg` favicon across `apps/web` and `apps/desktop`, and updated `useStudioStore.refreshAll()` to probe `/api/v1/system/status` before firing batch API requests.
- Replaced all state-institution sample terms with DC Comics entities across `normalizer.py`, UI, docs, and tests.
- Fixed Markdown modal rendering in `docs/studio.html` so `.md` files render cleanly instead of raw source text.
