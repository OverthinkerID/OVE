#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

echo "==> Running Python formatting, lint, typecheck, and pytest"
.venv/bin/ruff format --check .
.venv/bin/ruff check .
.venv/bin/mypy services/api/app services/inference-worker engines database scripts/benchmark/run_benchmark.py scripts/benchmark/prepare_dataset.py
.venv/bin/pytest -v

echo "==> Running Frontend typecheck, lint, unit tests, and production builds"
npm run typecheck
npm run lint
npm test
npm run build:web
npm run build:desktop

echo "==> All release verification gates passed."
