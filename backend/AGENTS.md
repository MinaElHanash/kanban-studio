# Backend Overview

Python 3.12 FastAPI backend managed with `uv`.

## Structure

- `pyproject.toml` / `uv.lock`: Python dependencies and `pytest` configuration.
- `app/main.py`: FastAPI app with startup DB initialization (`lifespan`), `GET /api/health`, auth routes (`/api/auth/login`, `/api/auth/logout`, `/api/auth/me`), board routes (`GET /api/board`, `PUT /api/board`), and static frontend serving at `/` from `STATIC_DIR`.
- `app/models.py`: Pydantic models (`Card`, `Column`, `BoardData` with referential integrity validation, `LoginRequest`, `UserResponse`).
- `app/auth.py`: PBKDF2-HMAC-SHA256 password hashing and signed `HttpOnly` session cookies (`pm_session`).
- `app/db.py`: SQLite persistence layer (`DB_PATH`) that auto-creates tables, seeds the default `user` / `password` account and initial 5-column Kanban board, and reads/writes JSON board documents.
- `app/ai.py`: Minimal OpenRouter `httpx` client using `OPENROUTER_API_KEY` (loaded from `.env` / environment) and default free structured-output model `z-ai/glm-5.3:free` (overridable via `OPENROUTER_MODEL`).
- `tests/`: Automated `pytest` suite (`test_health.py`, `test_api.py`, `test_ai_connectivity.py`).

## Commands

Run from `backend/`:

- `uv sync` - Install dependencies and update lockfile
- `uv run pytest -v` - Run backend unit and integration tests
- `uv run uvicorn app.main:app --reload --port 8000` - Run locally without Docker
