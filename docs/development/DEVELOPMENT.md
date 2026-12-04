# Development Guide

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- Rust + Cargo (required for building/running Tauri 2 desktop app in `apps/desktop/src-tauri`)

## Setup

1. Run `bash scripts/setup/dev-setup.sh`
2. Run `bash scripts/setup/dev.sh`

## Verification Commands

- Backend tests: `.venv/bin/pytest`
- Backend lint: `.venv/bin/ruff check services/api database services/inference-worker`
- Frontend typecheck: `npm run typecheck`
- Frontend tests: `npm test`
- Frontend build: `npm run build:web`
