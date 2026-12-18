# Kanban Studio

A full-stack Kanban Project Management web application with a Victorian Silicon interface, SQLite persistence, cookie-based authentication, and an integrated AI assistant powered by OpenRouter.

## Features

- **Authentication**: Sign in and sign out backed by PBKDF2-HMAC-SHA256 password hashing and signed `HttpOnly` session cookies (`user` / `password` seeded by default; multi-user database schema).
- **Interactive Kanban Board**: Five fixed stages with inline column renaming, pointer-accurate drag-and-drop card reordering and cross-column placement, and inline card creation, editing, and deletion.
- **SQLite Persistence**: Automatic database creation and seeding on startup (`/app/data/pm.db`, mounted to `./data/pm.db` on the host) with Pydantic referential integrity validation.
- **AI Project Assistant**: Collapsible right-hand chat sidebar using OpenRouter strict Structured Outputs and a deterministic patch engine (`create_card`, `edit_card`, `move_card`, `delete_card`, `rename_column`) with live board refresh, self-correcting validation retry, and automatic transient-error retry/fallback.

## Tech Stack

- **Frontend**: Next.js 16 (static export), React 19, TypeScript, Tailwind CSS v4, `@dnd-kit`, self-hosted `@fontsource/*` typography.
- **Backend**: Python 3.12, FastAPI, Pydantic v2, `httpx`, SQLite, managed with `uv`.
- **Packaging**: Single multi-stage Docker container serving both `/api/*` and the static Next.js frontend at `/`.
- **Testing**: `pytest` (backend), Vitest + Testing Library (frontend unit), Playwright (end-to-end against Docker).

## Quick Start (Docker)

1. Copy `.env.example` to `.env` and set your `OPENROUTER_API_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Start the application:
   - **Windows (PowerShell)**:
     ```powershell
     .\scripts\start.ps1
     ```
   - **macOS / Linux**:
     ```bash
     ./scripts/start.sh
     ```
3. Open `http://localhost:8000` and sign in with username `user` and password `password`.
4. Stop the container when finished:
   - **Windows**: `.\scripts\stop.ps1`
   - **macOS / Linux**: `./scripts/stop.sh`

## Running Tests

- **Backend**:
  ```bash
  cd backend
  uv run pytest -v
  ```
- **Frontend unit & lint**:
  ```bash
  cd frontend
  npm run test:unit
  npm run lint
  ```
- **End-to-end (against running Docker container)**:
  ```bash
  cd frontend
  PLAYWRIGHT_BASE_URL=http://localhost:8000 npm run test:e2e
  ```

## Documentation

- `docs/PLAN.md` - 10-part implementation plan, architecture decisions, and AI reliability criteria.
- `docs/DATABASE.md` - SQLite schema, JSON board contract, and integrity rules.
- `frontend/AGENTS.md`, `backend/AGENTS.md`, `scripts/AGENTS.md` - Component guides.
