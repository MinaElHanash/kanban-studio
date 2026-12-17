#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DATA_DIR="$ROOT_DIR/data"
ENV_FILE="$ROOT_DIR/.env"
IMAGE_NAME="pm-app"
CONTAINER_NAME="pm-app"

mkdir -p "$DATA_DIR"

echo "Building Docker image $IMAGE_NAME..."
docker build -t "$IMAGE_NAME" "$ROOT_DIR"

if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Removing existing container $CONTAINER_NAME..."
  docker rm -f "$CONTAINER_NAME" >/dev/null
fi

RUN_ARGS=(
  run -d
  --name "$CONTAINER_NAME"
  -p 8000:8000
  -v "$DATA_DIR:/app/data"
)

if [ -f "$ENV_FILE" ]; then
  RUN_ARGS+=(--env-file "$ENV_FILE")
fi

RUN_ARGS+=("$IMAGE_NAME")

echo "Starting container $CONTAINER_NAME..."
docker "${RUN_ARGS[@]}" >/dev/null

for _ in $(seq 1 30); do
  if curl -sf http://localhost:8000/api/health | grep -q '"status":"ok"'; then
    echo "Server is running at http://localhost:8000"
    exit 0
  fi
  sleep 0.5
done

echo "Container started but /api/health did not become ready in time." >&2
docker logs "$CONTAINER_NAME" >&2
exit 1
