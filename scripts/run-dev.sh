#!/usr/bin/env bash
# Start API first, wait for it to be ready, then start frontend.
# Ensures API is up before the app tries to call it (avoids ECONNREFUSED on first run).

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

API_PID=""
cleanup() {
  [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

# Start API in background
bash scripts/run-api.sh &
API_PID=$!

# Wait for port 8000 (timeout 90s for first-run pip install)
echo "Waiting for API on http://127.0.0.1:8000 ..."
for i in $(seq 1 90); do
  if curl -s -o /dev/null -w "" http://127.0.0.1:8000/api/review/pending 2>/dev/null; then
    echo "API ready."
    break
  fi
  [ $i -eq 90 ] && echo "Timeout waiting for API." && kill $API_PID 2>/dev/null && exit 1
  sleep 1
done

# Start frontend in foreground (so Ctrl+C stops both)
npm run dev --prefix frontend
