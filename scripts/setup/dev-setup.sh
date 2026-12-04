#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if command -v /opt/homebrew/opt/python@3.11/libexec/bin/python3 >/dev/null 2>&1; then
  PYTHON_BIN="/opt/homebrew/opt/python@3.11/libexec/bin/python3"
fi

echo "==> Creating Python virtual environment (.venv)..."
"$PYTHON_BIN" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "==> Installing Python API dependencies..."
pip install --upgrade pip
pip install -e "services/api[dev]"

echo "==> Running Alembic database migrations..."
mkdir -p OVE-Data/database
alembic -c database/alembic.ini upgrade head

echo "==> Installing Node workspace dependencies..."
npm install

echo "==> Setup complete."
