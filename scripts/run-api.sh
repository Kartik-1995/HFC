#!/usr/bin/env bash
# Start the API. Uses .venv if present; otherwise creates it and installs deps.
# Run from project root.

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -d ".venv" ]; then
  echo "[api] Creating .venv and installing Python deps (first run, may take a minute)..."
  python3 -m venv .venv || { echo "[api] Failed to create .venv"; exit 1; }
  .venv/bin/pip install -r requirements.txt || { echo "[api] pip install failed"; exit 1; }
  echo "[api] Done. Starting server..."
fi

source .venv/bin/activate
echo "[api] Uvicorn starting on http://127.0.0.1:8000"
exec python3 -m uvicorn api.server:app --host 127.0.0.1 --port 8000
