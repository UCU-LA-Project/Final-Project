#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

fail() {
  echo "Error: $1" >&2
  exit 1
}

command -v npm >/dev/null || fail "npm is not installed."
[ -x backend/.venv/bin/uvicorn ] || fail "Backend is not set up. Run:
  cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
[ -d UI/node_modules ] || fail "UI dependencies are missing. Run:
  cd UI && npm install"
grep -qs '^VITE_API_URL=' UI/.env UI/.env.development || fail "VITE_API_URL is not set. Add this line to UI/.env:
  VITE_API_URL=http://localhost:8000/api/v1"

trap 'exit' INT TERM
trap 'kill $(jobs -p) 2>/dev/null' EXIT

(cd backend && exec .venv/bin/uvicorn app.main:app --reload) &
(cd UI && exec npm run dev -- --strictPort) &

wait
