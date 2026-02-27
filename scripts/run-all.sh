#!/usr/bin/env bash
# Run the full system: API (port 8000) + frontend dev server (port 5173).
# From project root: ./scripts/run-all.sh

set -e
cd "$(dirname "$0")/.."

# Ensure Python deps
if ! python3 -c "import fastapi" 2>/dev/null; then
  echo "Installing Python dependencies..."
  pip install -r requirements.txt
fi

# Ensure frontend deps
if [ ! -d frontend/node_modules ]; then
  echo "Installing frontend dependencies..."
  (cd frontend && npm install)
fi

echo "Starting API on http://127.0.0.1:8000 ..."
python3 -m uvicorn api.server:app --host 127.0.0.1 --port 8000 &
API_PID=$!
trap "kill $API_PID 2>/dev/null" EXIT

sleep 2
echo "Starting frontend on http://localhost:5173 ..."
(cd frontend && npm run dev)
