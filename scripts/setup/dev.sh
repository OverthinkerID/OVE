#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if [ ! -d ".venv" ]; then
  echo "Python .venv not found. Run ./scripts/setup/dev-setup.sh first."
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

export PYTHONPATH="$REPO_ROOT:$REPO_ROOT/services/api"

echo "==> Starting FastAPI backend on port 8765..."
uvicorn app.main:app --app-dir services/api --host 127.0.0.1 --port 8765 --reload &
API_PID=$!

cleanup() {
  echo "==> Stopping backend (PID $API_PID)..."
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "==> Starting Web Studio on port 5173..."
npm run dev:web
