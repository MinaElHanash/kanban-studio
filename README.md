# Kanban Studio

A full-stack Kanban Project Management web application with a Victorian Silicon interface, multi-user authentication, Neon Postgres / SQLite persistence, and an integrated AI assistant powered by OpenRouter.

**Live Demo**: https://kanban-studio-orcin.vercel.app

## Features

- **Multi-User Authentication**: Create an account (`POST /api/auth/register`) or sign in (`POST /api/auth/login`) with PBKDF2-HMAC-SHA256 password hashing and signed `HttpOnly` session cookies. Each user gets their own isolated Kanban board (a demo `user` / `password` account is also seeded by default).
- **Interactive Kanban Board**: Five fixed stages with inline column renaming, pointer-accurate drag-and-drop card reordering and cross-column placement, and inline card creation, editing, and deletion.
- **Postgres & SQLite Persistence**: Uses hosted PostgreSQL (`DATABASE_URL` / `POSTGRES_URL`, e.g., Neon on Vercel) in production and falls back automatically to local SQLite (`/app/data/pm.db`, mounted to `./data/pm.db`) in Docker and local tests, with Pydantic referential integrity validation.
- **AI Project Assistant**: Collapsible right-hand chat sidebar using OpenRouter strict Structured Outputs and a deterministic patch engine (`create_card`, `edit_card`, `move_card`, `delete_card`, `rename_column`) with live board refresh, self-correcting validation retry, and automatic transient-error retry/fallback.

## Tech Stack

- **Frontend**: Next.js 16 (static export), React 19, TypeScript, Tailwind CSS v4, `@dnd-kit`, self-hosted `@fontsource/*` typography.
- **Backend**: Python 3.12, FastAPI, Pydantic v2, `httpx`, `psycopg`, SQLite, managed with `uv`.
- **Deployment**: Vercel Services (`vercel.json` composing Next.js `frontend/` and FastAPI `backend/` under one domain) with Neon Postgres, plus a single multi-stage `Dockerfile` for local hosting.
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
