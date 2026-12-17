#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

CONTAINER_CMD=""
if command -v docker >/dev/null && docker info >/dev/null; then
    CONTAINER_CMD="docker"
    echo "Using Docker"
elif command -v podman >/dev/null && podman info >/dev/null; then
    CONTAINER_CMD="podman"
    echo "Using Podman"
else
    echo "Docker or Podman is required to continue."
    exit 1
fi

"$CONTAINER_CMD" compose down && echo "Spinning down container..."

if [ -f ./.env ]; then
    rm -r ./.env && echo "removed .env"
fi

touch back_import.db
cp ./data/app.db ./back_import.db && echo "created backup database"

if [ -f ./data/app.db ]; then
    rm -rf ./data/app.db && echo "deleted original database"
fi
touch ./data/app.db
echo "rebuilding..."
./run.sh
