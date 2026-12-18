# Database Design

## Overview

The Project Management app supports dual database backends with the same two-table schema:
- **PostgreSQL (Cloud / Vercel)**: Used automatically when `DATABASE_URL` (or `POSTGRES_URL`) is set (for example, Neon Postgres connected via the Vercel Marketplace), using `psycopg` with `prepare_threshold=None` for PgBouncer / pooled serverless connections.
- **SQLite (Local / Docker / Tests)**: Used automatically when `DATABASE_URL` is unset (`DB_PATH`, defaulting to `/app/data/pm.db` inside Docker and mounted to `./data/pm.db` on the host).

Design goals:
- Multi-user accounts (`POST /api/auth/register` and `POST /api/auth/login`) where each user has their own isolated Kanban board, plus a default seeded demo account (`user` / `password`).
- Store each user's Kanban board as a single validated JSON document (`data_json`) matching the frontend `BoardData` shape for simplicity and atomic whole-board updates (both from UI edits and AI patch operations).
- Auto-create the database tables and default user/board on startup if they do not exist.

## Schema

Foreign keys are enabled on every connection (`PRAGMA foreign_keys = ON;`).

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    data_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### Column Notes

- **`users`**:
  - `id`: Auto-incrementing integer primary key.
  - `username`: Unique login name (e.g., `"user"`).
  - `password_hash`: Salted PBKDF2-HMAC-SHA256 hash stored as `pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>` using Python's standard library `hashlib`.
  - `created_at`: UTC ISO-8601 timestamp.
- **`boards`**:
  - `id`: Auto-incrementing integer primary key.
  - `user_id`: `UNIQUE` foreign key to `users(id)` enforcing 1 board per user for the MVP (easily relaxed by removing `UNIQUE` if multi-board support is added later).
  - `data_json`: UTF-8 JSON string serialized from a Pydantic-validated `BoardData` payload.
  - `updated_at`: UTC ISO-8601 timestamp updated on every write.

## Board JSON Format (`boards.data_json`)

Matches `frontend/src/lib/kanban.ts` directly:

```json
{
  "columns": [
    { "id": "col-backlog", "title": "Backlog", "cardIds": ["card-1", "card-2"] },
    { "id": "col-discovery", "title": "Discovery", "cardIds": ["card-3"] },
    { "id": "col-progress", "title": "In Progress", "cardIds": ["card-4", "card-5"] },
    { "id": "col-review", "title": "Review", "cardIds": ["card-6"] },
    { "id": "col-done", "title": "Done", "cardIds": ["card-7", "card-8"] }
  ],
  "cards": {
    "card-1": {
      "id": "card-1",
      "title": "Align roadmap themes",
      "details": "Draft quarterly themes with impact statements and metrics."
    }
  }
}
```

### Integrity Rules (Enforced by Pydantic Before Writing)

1. `columns` must be a non-empty list with unique column `id` values.
2. Every `cardId` referenced in any `column.cardIds` must exist as a key in `cards`, and no `cardId` may appear in more than one column.
3. Each entry `cards[key]` must have `card.id == key` and a non-empty `title`.
4. Every key in `cards` must be referenced by a column (no unreferenced orphan cards).

## Initialization and Seeding

On backend startup (and whenever `init_db()` runs):
1. Ensure parent directory of `DB_PATH` exists.
2. Open SQLite connection and execute `CREATE TABLE IF NOT EXISTS` for `users` and `boards`.
3. If username `"user"` does not exist in `users`, insert `"user"` with the PBKDF2-HMAC-SHA256 hash of `"password"`.
4. If that user does not yet have a row in `boards`, insert the default 5-column, 8-card initial board JSON.

## Persistence in Docker

- `scripts/start.ps1` and `scripts/start.sh` mount `./data` to `/app/data`.
- Because `DB_PATH=/app/data/pm.db`, all board updates survive page reloads, logouts, and container restarts.
