# Lexicon API

FastAPI backend for the editor in `UI/`. The endpoint contract is described in `UI/README.md`.
Alternatives come from the Word2Vec baseline trained in `ml/` (Skip-gram by default).

## Setup

Requires Python 3.13 (Gensim has no Python 3.14 build yet) and the trained model from `ml/`.

```sh
cd backend
python3.13 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m nltk.downloader wordnet averaged_perceptron_tagger_eng
```

## Run

```sh
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000/api/v1 (docs at http://localhost:8000/docs).

| Variable       | Default                      |
| -------------- | ---------------------------- |
| `MODEL_PATH`   | `../ml/models/skipgram.kv`   |
| `CORS_ORIGINS` | `http://localhost:5173`      |

## Test

```sh
python -m pytest
```
