# Project Management MVP Plan

## Current Progress

- **Completed and committed**: Parts 1 through 10 (all MVP parts complete: Docker/FastAPI scaffolding, Victorian Silicon UI with inline editing and exact cross-column drag-and-drop placement, auth sign-in/logout, SQLite schema, FastAPI auth/board CRUD API, full frontend-to-backend SQLite persistence, OpenRouter AI connectivity, authenticated `POST /api/chat` Structured Outputs, and collapsible Victorian Silicon AI Chat Sidebar UI with live board refresh and full E2E verification).
- **Next task**: All 10 MVP parts are complete and verified.

## Confirmed Architecture and Decisions

- **Frontend**: Next.js 16 static export (`output: "export"`) served by FastAPI at `/`.
- **Visual Theme**: Override default colors with **"Victorian Silicon"** from `.agents/rules/Theme.md`, refined per user review to:
  - Deep old-money oxblood / aged Bordeaux chrome (`#140608` canvas, `#1e070b`/`#2c0b11` headers, `#4a0e19` primary buttons — zero pinkish/magenta tones).
  - Warm bright aged-parchment columns (`#eee4d0`) and ivory cards (`#fcf8f0` -> `#f4ecdc`).
  - Antique/gilded gold (`#c9a55c`, `#e9d49c`, `#8c7340`) `1px` hairlines, subtle rounded corners (`4px`-`10px`), filigree corner ticks, PCB divider, and metallic gold sheen hover.
  - Self-hosted `@fontsource/*` fonts (`Cormorant Garamond`, `EB Garamond`, `Cinzel`, `JetBrains Mono`).
- **Drag and Drop**: Pointer-accurate collision detection (`pointerWithin` preferring cards, falling back to column and `closestCorners`), live `onDragOver` preview, and midpoint-aware `insertAfter` so cross-column drops land where placed (below existing cards / at bottom by default, not pushed to top).
- **Backend**: Python 3.12 + FastAPI managed by `uv`, exposing `/api/*` and serving static frontend assets on port `8000`.
- **Persistence**: Local SQLite database (`/app/data/pm.db`, mounted from `./data` on the host), auto-created on startup with multi-user-ready schema storing each board as validated JSON (`docs/DATABASE.md`).
- **Auth (MVP)**: Hardcoded credentials (`user` / `password`) backed by SQLite `users` table (PBKDF2-HMAC-SHA256) and signed `HttpOnly` session cookies (`pm_session`).
- **AI Integration**: OpenRouter (`nvidia/nemotron-3.5-super-vl:free`, with automatic retry on transient TLS/EOF drops and fallback to `z-ai/glm-5.3:free` / `liquid/lfm-3-1.7b:free`, overridable via `OPENROUTER_MODEL`, supporting strict `structured_outputs`) using `OPENROUTER_API_KEY` from `.env` in the project root, returning Structured Outputs (`reply` + optional `updated_board`). AI may create/edit/move/delete cards and rename columns while keeping the 5 columns fixed; chat history is kept in the browser session; sidebar defaults to closed.
- **Packaging & Testing**: Single multi-stage `Dockerfile` + Windows/macOS/Linux scripts in `scripts/`. Playwright uses native Chrome (`channel: process.env.PLAYWRIGHT_CHANNEL || "chrome"`) and `PLAYWRIGHT_BASE_URL=http://localhost:8000` against the live Docker container.
- **Workflow & Standards**: Simple, idiomatic code; no over-engineering; no emojis anywhere; root-cause debugging with evidence; **commit each completed part to git before starting the next part**; call the user via `agentring call` (`--ai --voice Orus --agent-name Gemini --agents none`) after each completed part per `.agents/rules/Code_of_Conduct.md`.

---

## Part 1: Plan

### Checklist
- [x] Review `AGENTS.md`, `docs/PLAN.md`, `.agents/rules/Theme.md`, `.agents/rules/Code_of_Conduct.md`, and existing `frontend/` code.
- [x] Enrich `docs/PLAN.md` with detailed checklists, tests, and success criteria for Parts 1-10.
- [x] Create `frontend/AGENTS.md` describing the existing frontend codebase and conventions.
- [x] Review and obtain user approval on the enriched `docs/PLAN.md` and `frontend/AGENTS.md`.

### Tests and Verification
- Verify `docs/PLAN.md` covers all 10 parts with actionable substeps, test commands, and pass criteria.
- Verify `frontend/AGENTS.md` accurately matches the files, dependencies, and test scripts in `frontend/`.

### Success Criteria
- Both documentation files are accurate, concise, emoji-free, and approved by the user before Part 2 begins.

---

## Part 2: Scaffolding

### Checklist
- [x] Initialize `backend/` Python project with `uv` (`backend/pyproject.toml`, `backend/uv.lock`) containing `fastapi`, `uvicorn[standard]`, `httpx`, `pydantic`, `python-dotenv`, and dev dependencies `pytest`, `pytest-asyncio`.
- [x] Create `backend/app/main.py` with `GET /api/health` returning `{"status": "ok"}` and static file serving at `/` (initial hello-world HTML that fetches and displays `/api/health`).
- [x] Add `Dockerfile` and `.dockerignore` packaging the FastAPI backend with `uv`.
- [x] Create start and stop scripts in `scripts/`: `start.ps1`, `stop.ps1` (Windows), `start.sh`, `stop.sh` (macOS/Linux).
- [x] Update `backend/AGENTS.md` and `scripts/AGENTS.md`.
- [x] Add `backend/tests/test_health.py`.

### Tests and Verification
- Backend unit test: `uv run pytest` inside `backend/` verifies `GET /api/health` returns `200` and `GET /` serves the hello-world HTML.
- Container test: run `scripts/start.ps1`, curl `http://localhost:8000/` and `http://localhost:8000/api/health`, verify both succeed, then run `scripts/stop.ps1`.

### Success Criteria
- Docker container builds cleanly, starts via `scripts/start.ps1`, serves the hello-world page at `http://localhost:8000/`, successfully fetches `/api/health` from the browser/client, and stops cleanly via `scripts/stop.ps1`.

---

## Part 3: Add in Frontend

### Checklist
- [x] Configure `frontend/next.config.ts` with `output: "export"` for static builds (`frontend/out/`).
- [x] Install self-hosted `@fontsource/cormorant-garamond`, `@fontsource/eb-garamond`, `@fontsource/cinzel`, and `@fontsource/jetbrains-mono`.
- [x] Restyle `frontend/src/app/layout.tsx`, `globals.css`, and all Kanban components (`KanbanBoard`, `KanbanColumn`, `KanbanCard`, `KanbanCardPreview`, `NewCardForm`) into the "Victorian Silicon" theme from `.agents/rules/Theme.md`.
- [x] Add inline card editing (`title` and `details`) in `KanbanCard.tsx`, wired through `KanbanColumn.tsx` and `KanbanBoard.tsx`, ensuring interactive controls do not accidentally trigger drag-and-drop.
- [x] Update `Dockerfile` to a multi-stage build (Node stage builds `frontend/out/`, Python/`uv` stage copies `frontend/out/` and serves it at `/`).
- [x] Update `frontend/AGENTS.md` to reflect static export, theme tokens, and card editing.
- [x] Add/update Vitest unit/component tests and Playwright E2E tests (including card editing).

### Tests and Verification
- Frontend unit/component tests: `npm run test:unit` (Vitest) covering `moveCard`, 5-column render, column rename, card create, inline card edit, and card delete.
- Frontend static build & lint: `npm run lint` and `npm run build` succeed cleanly.
- Docker integration & E2E: build and start Docker container, verify `http://localhost:8000/` renders the Victorian Silicon Kanban board, and run Playwright E2E tests against `http://localhost:8000`.

### Success Criteria
- `http://localhost:8000/` served by FastAPI inside Docker displays the full Victorian Silicon Kanban board with drag-and-drop, column renaming, and card create/edit/delete; all unit and E2E tests pass.

---

## Part 4: Add in a Fake User Sign-In Experience

### Checklist
- [x] Create `frontend/src/components/LoginForm.tsx` styled in Victorian Silicon accepting `user` / `password` and displaying a clear error for invalid credentials.
- [x] Gate `KanbanBoard` in `frontend/src/app/page.tsx` behind sign-in state so unauthenticated users see the login screen at `/`.
- [x] Add a Logout button in the Kanban header returning the user to the login screen.
- [x] Add Vitest component tests and Playwright E2E tests covering invalid login, valid login (`user` / `password`), board access, and logout.

### Tests and Verification
- `npm run test:unit`: verifies login gate, error message on wrong credentials, successful login reveals board, logout returns to login screen.
- `npm run test:e2e` against Docker container on `http://localhost:8000`: verifies full sign-in, board interactions, and sign-out flow.

### Success Criteria
- First visit to `/` requires signing in with `user` / `password`; invalid logins are rejected; logout cleanly returns to the sign-in form; all unit and E2E tests pass.

---

## Part 5: Database Modeling

### Checklist
- [x] Design SQLite schema supporting multiple users (`users` table) and one JSON Kanban board per user (`boards` table storing `data_json`).
- [x] Document schema, constraints, default user/board seeding, auto-creation behavior, and JSON structure in `docs/DATABASE.md`.
- [x] Present `docs/DATABASE.md` to the user and obtain sign-off before implementing Part 6.

### Tests and Verification
- Verify schema supports future multi-user expansion, enforces 1 board per user for MVP, and cleanly maps to the frontend `BoardData` JSON shape.

### Success Criteria
- `docs/DATABASE.md` is complete, concise, and explicitly approved by the user.

---

## Part 6: Backend

### Checklist
- [x] Implement `backend/app/db.py`: auto-create SQLite database and tables if missing, seed default `user` (`password` hashed with PBKDF2-HMAC-SHA256) and default 5-column Kanban board JSON, and provide board read/write functions.
- [x] Implement `backend/app/models.py`: Pydantic schemas for `Card`, `Column`, `BoardData` (with referential integrity checks between `columns[].cardIds` and `cards`), and auth payloads.
- [x] Implement `backend/app/auth.py`: password verification, signed `HttpOnly` session cookies, and `get_current_user` dependency.
- [x] Add FastAPI routes in `backend/app/main.py`: `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/board`, `PUT /api/board`.
- [x] Write thorough `pytest` unit/integration tests in `backend/tests/test_api.py` using isolated temporary SQLite databases.
- [x] Update `backend/AGENTS.md`.

### Tests and Verification
- `uv run pytest` inside `backend/`: tests DB auto-creation on fresh path, default seeding, login success/failure, `HttpOnly` cookie session, logout clearing session, unauthorized `401` on `/api/board`, `GET /api/board`, `PUT /api/board` persistence across requests, and `422` validation on malformed board payloads.

### Success Criteria
- Database is created automatically when absent; all auth and Kanban CRUD routes pass `pytest` with zero failures.

---

## Part 7: Frontend + Backend

### Checklist
- [x] Create `frontend/src/lib/api.ts` wrapping `/api/auth/*` and `/api/board` with `credentials: "same-origin"`.
- [x] Update `frontend/src/app/page.tsx` and `LoginForm.tsx` to authenticate via `/api/auth/login`, check session on load via `/api/auth/me`, and sign out via `/api/auth/logout`.
- [x] Update `KanbanBoard.tsx` to load board state from `GET /api/board` and persist column renames, card additions, inline edits, deletions, and drag-and-drop moves via `PUT /api/board` with loading and error feedback.
- [x] Update unit tests (mocked API) and Playwright E2E tests (real backend + SQLite persistence across browser reloads and container restarts).

### Tests and Verification
- `npm run test:unit` (Vitest) verifying API-backed auth and board state mutations.
- `uv run pytest` (backend).
- Docker container E2E test (`npm run test:e2e` against `http://localhost:8000`): sign in, rename a column, add/edit/move/delete cards, reload the page, confirm all changes persist from SQLite, sign out, and confirm protected state clears.

### Success Criteria
- Full persistent Kanban board running in Docker; changes survive page reloads and container restarts (via mounted `./data` SQLite file); all unit, backend, and E2E tests pass.

---

## Part 8: AI Connectivity

### Checklist
- [x] Implement `backend/app/ai.py` with a minimal OpenRouter client using `httpx`, `OPENROUTER_API_KEY` from `.env`/environment, and free model `z-ai/glm-5.3:free` (overridable via `OPENROUTER_MODEL`).
- [x] Ensure `scripts/start.ps1` and `scripts/start.sh` pass `.env` to the Docker container.
- [x] Add `backend/tests/test_ai_connectivity.py` with both mocked HTTP tests and a live `"2+2"` OpenRouter connectivity test.

### Tests and Verification
- `uv run pytest backend/tests/test_ai_connectivity.py`: mocked unit test passes and live OpenRouter call confirms `2+2` returns `4` using `openai/gpt-oss-120b`.

### Success Criteria
- Backend reliably authenticates to OpenRouter with `OPENROUTER_API_KEY` and receives valid responses from `openai/gpt-oss-120b`.

---

## Part 9: AI Kanban Structured Outputs

### Checklist
- [x] Define Structured Output models in `backend/app/models.py`: `ChatMessage`, `ChatRequest`, `AIChatOutput` (`reply: str`, `updated_board: BoardData | None`), and `ChatResponse` (`reply: str`, `board: BoardData`, `board_updated: bool`).
- [x] Extend `backend/app/ai.py` to send a clear system prompt, the current board JSON, conversation history, and user message to OpenRouter using JSON Schema `response_format` Structured Outputs.
- [x] Add `POST /api/chat` in `backend/app/main.py` (authenticated via `get_current_user`), validating any returned `updated_board`, saving it to SQLite when present, and returning the reply plus current board state.
- [x] Add comprehensive tests in `backend/tests/test_chat.py` covering Q&A without edits, creating cards, editing cards, moving cards, deleting cards, renaming columns, multi-card batch updates, SQLite persistence, and error handling on invalid AI responses.

### Tests and Verification
- `uv run pytest backend/tests/test_chat.py`: mocked structured-output tests cover all operations and edge cases, plus a live OpenRouter integration check verifying structured JSON output and board mutation.

### Success Criteria
- `POST /api/chat` consistently returns valid structured output, answers questions accurately without corrupting the board, and cleanly persists single or multi-card changes to SQLite.

---

## Part 10: AI Chat Sidebar UI

### Checklist
- [x] Build `frontend/src/components/AiChatSidebar.tsx` styled in Victorian Silicon (collapsible right-hand drawer defaulting to closed, in-memory session message history, prompt input, loading state, error banner, and `Board Updated` indicator).
- [x] Add `sendChatMessage` to `frontend/src/lib/api.ts` and integrate `AiChatSidebar` into `KanbanBoard.tsx` and `page.tsx`.
- [x] Automatically refresh the Kanban board UI state whenever `POST /api/chat` returns `board_updated: true`.
- [x] Add Vitest component tests for the AI chat sidebar (`AiChatSidebar.test.tsx`: toggle default closed, sending messages, rendering replies, history forwarding, live board refresh on update, error handling).
- [x] Add Playwright E2E test verifying live AI chat interaction, automatic board refresh, and SQLite persistence in the running Docker container.
- [x] Perform final end-to-end verification of `scripts/start.ps1`, full UI/API/AI workflows, and `scripts/stop.ps1`.

### Tests and Verification
- `npm run test:unit`, `uv run pytest`, `npm run build`, and `npm run test:e2e` against the running Docker container on `http://localhost:8000`.

### Success Criteria
- Users can chat with the AI in the Victorian Silicon sidebar, ask questions about their project, and instruct the AI to create, edit, or move one or more cards with immediate UI refresh and SQLite persistence.

---

## AI Feature Reliability & Integrity Success Criteria (Hardening)

To prevent LLM referential drift (e.g., dangling `cardIds`, orphan cards, truncated untouched cards), raw Pydantic tracebacks in the UI, or transient OpenRouter drops, the AI subsystem MUST satisfy all criteria below:

1. **Deterministic Patch Engine (No Full-Board Echo)**:
   - The LLM returns structured `operations` (`create_card`, `edit_card`, `move_card`, `delete_card`, `rename_column`) plus `reply`, never raw full-board JSON.
   - Python executes operations atomically on a deep copy of the current board, guaranteeing untouched cards/columns are never dropped or corrupted and fixed column IDs/order are preserved.
   - Every board invariant (`BoardData` Pydantic integrity) is validated before writing to SQLite.
2. **Resilient Reference Resolution & Self-Correcting Validation**:
   - Column and card references resolve by exact ID first, then unique case-insensitive exact title match.
   - If the LLM returns malformed JSON or an invalid operation (e.g., unknown card/column), the backend performs one automatic corrective retry feeding the validation error back to the model.
   - If validation still fails, SQLite is never modified and the API returns a concise, human-readable error message (never raw Pydantic validation tracebacks or `errors.pydantic.dev` URLs).
3. **Transport & Upstream Fault Tolerance**:
   - Primary free structured-output model is `nvidia/nemotron-3.5-super-vl:free` with fallback to `z-ai/glm-5.3:free` (overridable via `OPENROUTER_MODEL`).
   - Transient TLS/EOF/disconnect errors (`httpx.TransportError`) retry automatically on a fresh HTTP client connection; upstream `429`/`5xx` responses automatically fall back.
4. **Full Live Scenario Verification Matrix (100% Pass)**:
   - **A (Q&A only)**: Board questions return accurate replies with `board_updated: false` and zero mutations.
   - **B (Create card)**: Adds a card to a target column with a unique generated ID; all existing cards remain intact.
   - **C (Edit card)**: Updates title and/or details of one card without altering others.
   - **D (Move card)**: Moves a card between columns (supporting `top` / `bottom` placement) with zero duplicates.
   - **E (Delete card)**: Deletes a card cleanly from both `cards` and its column's `cardIds` with zero dangling references.
   - **F (Rename column)**: Renames a fixed column while preserving its ID and cards.
   - **G (Multi-operation batch)**: Executes create + edit + move + delete in a single user prompt atomically.
   - **H (Multi-turn conversation)**: Follow-up prompt referencing a prior turn executes cleanly using session history.
   - **I (Live Docker E2E)**: Real Chrome Playwright E2E test through the Victorian Silicon sidebar covers Q&A, create, move, delete, immediate DOM refresh, and SQLite persistence across browser reload.
