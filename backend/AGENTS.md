# Backend Overview

Python 3.12 FastAPI backend managed with `uv`.

## Structure

- `pyproject.toml` / `uv.lock`: Python dependencies and `pytest` configuration.
- `app/main.py`: FastAPI app with startup DB initialization (`lifespan`), `GET /api/health`, auth routes (`/api/auth/login`, `/api/auth/logout`, `/api/auth/me`), board routes (`GET /api/board`, `PUT /api/board`), AI chat route (`POST /api/chat`), and static frontend serving at `/` from `STATIC_DIR`.
- `app/models.py`: Pydantic models (`Card`, `Column`, `BoardData` with referential integrity validation, `LoginRequest`, `UserResponse`, `ChatMessage`, `ChatRequest`, `AIChatOutput`, `ChatResponse`).
- `app/auth.py`: PBKDF2-HMAC-SHA256 password hashing and signed `HttpOnly` session cookies (`pm_session`).
- `app/db.py`: SQLite persistence layer (`DB_PATH`) that auto-creates tables, seeds the default `user` / `password` account and initial 5-column Kanban board, and reads/writes JSON board documents.
- `app/ai.py`: OpenRouter `httpx` client (`OPENROUTER_API_KEY` from `.env`/environment, default free model `nvidia/nemotron-3.5-super-vl:free` with automatic retry on transient TLS/EOF errors and fallback to `z-ai/glm-5.3:free` / `liquid/lfm-3-1.7b:free` on `429`/`5xx`, overridable via `OPENROUTER_MODEL`) with strict JSON Schema Structured Outputs (`KANBAN_CHAT_RESPONSE_FORMAT`) and fixed-column / board-integrity validation.
- `tests/`: Automated `pytest` suite (`test_health.py`, `test_api.py`, `test_ai_connectivity.py`, `test_chat.py`).

## Commands

Run from `backend/`:

- `uv sync` - Install dependencies and update lockfile
- `uv run pytest -v` - Run backend unit and integration tests
- `uv run uvicorn app.main:app --reload --port 8000` - Run locally without Docker
