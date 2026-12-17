#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="pm-app"

if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Stopping container $CONTAINER_NAME..."
  docker rm -f "$CONTAINER_NAME" >/dev/null
  echo "Container $CONTAINER_NAME stopped."
else
  echo "Container $CONTAINER_NAME is not running."
fi
