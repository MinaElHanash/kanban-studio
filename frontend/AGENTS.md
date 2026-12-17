# Frontend Overview

## Purpose

The `frontend/` directory contains the Next.js web application for the Project Management MVP Kanban board. It is statically exported (`output: "export"` to `frontend/out/`) during Docker builds and served directly at `/` by the FastAPI backend.

## Tech Stack

- **Framework**: Next.js `16.1.6` (App Router, static export) + React `19.2.3` + TypeScript `5`
- **Styling & Theme**: Tailwind CSS `v4` (`@tailwindcss/postcss`) styled in **"Victorian Silicon"** per `.agents/rules/Theme.md` (obsidian/maroon velvet dark surfaces, aged parchment editorial cards/columns, antique gold `1px` hairlines, SVG film-grain, damask lattice, and metallic gold sheen)
- **Self-Hosted Fonts**: `@fontsource/cormorant-garamond`, `@fontsource/eb-garamond`, `@fontsource/cinzel`, `@fontsource/jetbrains-mono`
- **Drag and Drop**: `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/utilities`
- **Testing**: Vitest (`jsdom`, Testing Library) and Playwright (Chromium)

## Directory Structure

- `next.config.ts`: Static export configuration (`output: "export"`, `images.unoptimized: true`).
- `vitest.config.ts`: Vitest config (`jsdom`, `@` alias to `./src`, matches `src/**/*.{test,spec}.{ts,tsx}`).
- `playwright.config.ts`: Playwright E2E config targeting `tests/` on Chromium; respects `PLAYWRIGHT_BASE_URL` (e.g. `http://localhost:8000` for Docker verification).
- `src/app/`:
  - `layout.tsx`: Root layout loading self-hosted `@fontsource/*` fonts.
  - `globals.css`: Victorian Silicon CSS tokens, damask lattice, film grain, monogram crest spin, PCB pulse divider, and gold sheen card hover effects.
  - `page.tsx`: Entry route checking `/api/auth/me`, gating `<KanbanBoard />` behind `<LoginForm />`, loading board state from `GET /api/board`, and persisting mutations via `PUT /api/board`.
  - `page.test.tsx`: Component tests mocking `@/lib/api` for session restore, login, invalid credentials, board persistence, and logout.
- `src/lib/`:
  - `api.ts`: Fetch client (`credentials: "same-origin"`) for `/api/auth/*` and `/api/board`.
  - `kanban.ts`: Core types (`Card`, `Column`, `BoardData`), `initialData` (5 default columns, 8 sample cards), pure drag-and-drop reducer `moveCard`, and `createId`.
  - `kanban.test.ts`: Unit tests for `moveCard` (same-column reorder, above/below cross-column placement, drop onto column end).
- `src/components/`:
  - `LoginForm.tsx`: Victorian Silicon sign-in form accepting username and password with inline error feedback.
  - `KanbanBoard.tsx`: Top-level board state, `@dnd-kit/core` `DndContext`, Victorian Silicon masthead with logout control, and 5-column spread. Handles drag-and-drop, column rename, card add, inline card edit, and card delete.
  - `KanbanColumn.tsx`: Droppable column (`useDroppable`), Roman numeral header (`§ I`-`§ V`), wax-seal card counter, editable title, sortable card list, and `NewCardForm`.
  - `KanbanCard.tsx`: Sortable parchment card with inline `Edit` / `Save` / `Cancel` mode (drag disabled while editing) and `Remove` action.
  - `KanbanCardPreview.tsx`: DragOverlay card preview.
  - `NewCardForm.tsx`: Collapsible inline form for adding cards.
  - `KanbanBoard.test.tsx`: Unit/component tests covering 5-column render, column rename, card create/edit/delete.
- `tests/kanban.spec.ts`: Playwright E2E tests for load, card add, inline card edit, and cross-column drag-and-drop.

## Commands

Run from `frontend/`:

- `npm run dev` - Start Next.js dev server
- `npm run build` - Build static export into `frontend/out/`
- `npm run lint` - Run ESLint
- `npm run test:unit` - Run Vitest unit and component tests
- `npm run test:e2e` - Run Playwright E2E tests (set `PLAYWRIGHT_BASE_URL=http://localhost:8000` to test Docker container)
