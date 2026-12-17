# Server Scripts

Cross-platform Docker lifecycle scripts for the Project Management MVP (`pm-app` on `http://localhost:8000`).

## Scripts

- **Windows (PowerShell)**:
  - `.\scripts\start.ps1` - Builds the Docker image, mounts `./data` to `/app/data`, loads `.env` if present, starts `pm-app` on port `8000`, and waits for `/api/health`.
  - `.\scripts\stop.ps1` - Stops and removes the `pm-app` container.
- **macOS / Linux (Bash)**:
  - `./scripts/start.sh` - Builds and starts `pm-app` on port `8000`, waits for `/api/health`.
  - `./scripts/stop.sh` - Stops and removes the `pm-app` container.
