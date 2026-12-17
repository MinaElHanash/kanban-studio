# The Project Management MVP web app

## Business Requirements

This project is building a Project Management App. Key features:
- A user can sign in
- When signed in, the user sees a Kanban board representing their project
- The Kanban board has fixed columns that can be renamed
- The cards on the Kanban board can be moved with drag and drop, created, deleted, and edited inline
- There is an AI chat feature in a sidebar; the AI is able to create / edit / move one or more cards

## Limitations

For the MVP, there will only be a user sign in (hardcoded to 'user' and 'password') but the database supports multiple users for future expansion.

For the MVP, there will only be 1 Kanban board per signed in user.

For the MVP, this runs locally in a Docker container on `http://localhost:8000`.

## Technical Decisions

- Next.js 16 frontend (`frontend/`, statically exported via `output: "export"` to `frontend/out/`)
- Python 3.12 FastAPI backend (`backend/`), serving the static Next.js site at `/` and `/api/*` endpoints
- Everything packaged into a single multi-stage Docker container (`Dockerfile`)
- Use `uv` as the package manager for Python in `backend/` and the Docker container
- Use OpenRouter for AI calls (`OPENROUTER_API_KEY` is in `.env` in the project root)
- Use `nvidia/nemotron-3.5-super-vl:free` (free OpenRouter model supporting strict Structured Outputs, with automatic transient SSL/rate-limit retry & fallback; overridable via `OPENROUTER_MODEL`)
- Use SQLite local database (`/app/data/pm.db`, mounted to `./data/pm.db`), auto-created if it does not exist (see `docs/DATABASE.md`)
- Start and Stop server scripts for Windows, macOS, and Linux in `scripts/`

## Visual Theme (Override)

Per user direction, the default palette is overridden by `.agents/rules/Theme.md` (**Victorian Silicon**), refined as follows:
- **Old-Money Dark Oxblood / Aged Bordeaux** (NOT pinkish/magenta): `#140608` (canvas), `#1e070b` / `#2c0b11` (masthead and column headers), `#4a0e19` (primary action buttons), `#160508` (telemetry/badges)
- **Bright Aged Parchment & Ivory**: `#eee4d0` (column spreads), `#fcf8f0` -> `#f4ecdc` (cards), `#5a6472` (supporting text on light)
- **Antique & Gilded Gold**: `#c9a55c`, `#e9d49c`, `#8c7340` (`1px` hairline borders, filigree corners, gold sheen hover)
- **Subtle Modern Rounding**: `4px`-`10px` corners (modern and sharp, not bubbly SaaS)
- **Self-Hosted Fonts (`@fontsource/*`)**: `Cormorant Garamond` (display), `EB Garamond` (body), `Cinzel` (small-caps / Roman numerals `§ I`-`§ V`), `JetBrains Mono` (telemetry/tags)
- All new UI (including the Part 10 AI chat sidebar) must match this exact visual system.

## Coding Standards and Workflow

1. Use latest versions of libraries and idiomatic approaches as of today.
2. Keep it simple - NEVER over-engineer, ALWAYS simplify, NO unnecessary defensive programming. No extra features - focus on simplicity.
3. Be concise. Keep README minimal. IMPORTANT: no emojis ever.
4. When hitting issues, always identify root cause before trying a fix. Do not guess. Prove with evidence, then fix the root cause.
5. **Git commits**: Commit each completed part cleanly to git before starting the next part.
6. **Voice briefings**: Follow `.agents/rules/Code_of_Conduct.md` and call the user after completing each part using `agentring call --ai --voice Orus --agent-name Gemini --agents none --instructions @<file> --json "<reason>"` (with the mandatory `[STYLE & LANGUAGE OVERRIDE — STRICT]` block at the top of the instructions file).

## Working Documentation

All documents for planning and executing this project live in `docs/`:
- `docs/PLAN.md` - Master 10-part checklist, confirmed decisions, tests, and progress (All Parts 1-10 complete and committed).
- `docs/DATABASE.md` - Approved SQLite schema, JSON integrity rules, and seeding behavior.
- `frontend/AGENTS.md`, `backend/AGENTS.md`, `scripts/AGENTS.md` - Component-level guides.
