# Lexicon API

FastAPI backend for the editor in `UI/`. The endpoint contract is described in `UI/README.md`.
For now it returns mock data for "write", "important" and "help".

## Setup

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```sh
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000/api/v1 (docs at http://localhost:8000/docs).
Allowed origins are set with `CORS_ORIGINS` (default `http://localhost:5173`).

## Test

```sh
python -m pytest
```
