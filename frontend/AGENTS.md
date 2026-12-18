# Frontend Overview

## Purpose

The `frontend/` directory contains the Next.js web application for the Project Management MVP Kanban board. It is statically exported (`output: "export"` to `frontend/out/`) during Docker builds and served directly at `/` by the FastAPI backend.

## Tech Stack

- **Framework**: Next.js `16.1.6` (App Router, static export) + React `19.2.3` + TypeScript `5`
- **Styling & Theme**: Tailwind CSS `v4` (`@tailwindcss/postcss`) styled in refined **"Victorian Silicon"** per `.agents/rules/Theme.md` and user review: deep old-money oxblood/aged-Bordeaux chrome (`#140608`, `#1e070b`, `#2c0b11`, `#4a0e19` — no pinkish/magenta tones), warm bright aged-parchment columns (`#eee4d0`), ivory cards (`#fcf8f0` -> `#f4ecdc`), antique gold `1px` hairlines (`#c9a55c`/`#e9d49c`/`#8c7340`), subtle modern rounded corners (`4px`-`10px`), SVG film-grain, damask lattice, and metallic gold sheen.
- **Self-Hosted Fonts**: `@fontsource/cormorant-garamond`, `@fontsource/eb-garamond`, `@fontsource/cinzel`, `@fontsource/jetbrains-mono`
- **Drag and Drop**: `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/utilities`
- **Testing**: Vitest (`jsdom`, Testing Library) and Playwright (Chromium)

## Directory Structure

- `next.config.ts`: Static export configuration (`output: "export"`, `images.unoptimized: true`).
- `vitest.config.ts`: Vitest config (`jsdom`, `@` alias to `./src`, matches `src/**/*.{test,spec}.{ts,tsx}`).
- `playwright.config.ts`: Playwright E2E config targeting `tests/` using native Chrome (`channel: process.env.PLAYWRIGHT_CHANNEL || "chrome"`); respects `PLAYWRIGHT_BASE_URL` (e.g. `http://localhost:8000` for Docker verification).
- `src/app/`:
  - `layout.tsx`: Root layout loading self-hosted `@fontsource/*` fonts.
  - `globals.css`: Victorian Silicon CSS tokens, damask lattice, film grain, monogram crest spin, PCB pulse divider, and gold sheen card hover effects.
  - `page.tsx`: Entry route checking `/api/auth/me`, gating `<KanbanBoard />` behind `<LoginForm />`, loading board state from `GET /api/board`, and persisting mutations via `PUT /api/board`.
  - `page.test.tsx`: Component tests mocking `@/lib/api` for session restore, login, invalid credentials, board persistence, and logout.
- `src/lib/`:
  - `api.ts`: Fetch client (`credentials: "same-origin"`) for `/api/auth/*` (including `registerUser` and `loginUser`), `/api/board`, and `/api/chat` (`sendChatMessage`).
  - `kanban.ts`: Core types (`Card`, `Column`, `BoardData`), `initialData` (5 default columns, 8 sample cards), pure drag-and-drop reducer `moveCard`, and `createId`.
  - `kanban.test.ts`: Unit tests for `moveCard` (same-column reorder, above/below cross-column placement, drop onto column end).
- `src/components/`:
  - `LoginForm.tsx`: Victorian Silicon Sign In / Create Account form with tab switcher, password confirmation check, and inline error feedback.
  - `KanbanBoard.tsx`: Top-level board state, `@dnd-kit/core` `DndContext` (with `pointerWithin` -> `closestCorners` collision detection, live `onDragOver`, and midpoint-aware `insertAfter` placement), Victorian Silicon masthead with telemetry/sync status (`SAVED`/`SAVING`/`SYNC ERROR`), AI Assistant toggle button, and logout control, plus 5-column spread and collapsible `AiChatSidebar`. Handles drag-and-drop, debounced column rename persistence, card add, inline card edit, card delete, and live board replacement from AI chat updates.
  - `AiChatSidebar.tsx`: Collapsible right-hand Victorian Silicon AI chat drawer (defaulting to closed) with in-memory browser session history, loading state, error alert, `Board Updated` indicator, and automatic board refresh callback.
  - `AiChatSidebar.test.tsx`: Vitest component tests covering closed-by-default toggle, Q&A vs board-mutation live refresh, conversation history forwarding, and error alerts.
  - `KanbanColumn.tsx`: Droppable column (`useDroppable`), Roman numeral header (`§ I`-`§ V`), wax-seal card counter, editable title, sortable card list, and `NewCardForm`.
  - `KanbanCard.tsx`: Sortable parchment card with inline `Edit` / `Save` / `Cancel` mode (drag disabled while editing) and `Remove` action.
  - `KanbanCardPreview.tsx`: DragOverlay card preview.
  - `NewCardForm.tsx`: Collapsible inline form for adding cards.
  - `KanbanBoard.test.tsx`: Unit/component tests covering 5-column render, column rename, card create/edit/delete.
- `tests/kanban.spec.ts`: Playwright E2E tests verifying login rejection, valid login, column rename, card create, inline card edit, cross-column bottom drop placement, SQLite persistence across browser reload and logout/login, and live AI chat sidebar board updates with reload persistence (resetting seed board afterwards).

## Commands

Run from `frontend/`:

- `npm run dev` - Start Next.js dev server
- `npm run build` - Build static export into `frontend/out/`
- `npm run lint` - Run ESLint
- `npm run test:unit` - Run Vitest unit and component tests
- `npm run test:e2e` - Run Playwright E2E tests (set `PLAYWRIGHT_BASE_URL=http://localhost:8000` to test Docker container)
