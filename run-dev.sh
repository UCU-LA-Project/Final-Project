#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

fail() {
  echo "Error: $1" >&2
  exit 1
}

command -v npm >/dev/null || fail "npm is not installed."
[ -x backend/.venv/bin/uvicorn ] || fail "Backend is not set up. Run:
  cd backend && python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
backend/.venv/bin/python -c "import gensim, nltk; nltk.pos_tag(['a']); nltk.corpus.wordnet.synsets('a')" 2>/dev/null || fail "Backend dependencies or NLTK data are missing. Run:
  cd backend && source .venv/bin/activate && pip install -r requirements.txt && python -m nltk.downloader wordnet averaged_perceptron_tagger_eng"
[ -f "${MODEL_PATH:-ml/models/skipgram.kv}" ] || fail "Word2Vec model is missing. Run:
  cd ml && python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python train_word2vec.py"
[ -d UI/node_modules ] || fail "UI dependencies are missing. Run:
  cd UI && npm install"
grep -qs '^VITE_API_URL=' UI/.env UI/.env.development || fail "VITE_API_URL is not set. Add this line to UI/.env:
  VITE_API_URL=http://localhost:8000/api/v1"

trap 'exit' INT TERM
trap 'kill $(jobs -p) 2>/dev/null' EXIT

(cd backend && exec .venv/bin/uvicorn app.main:app --reload) &
(cd UI && exec npm run dev -- --strictPort) &

wait
