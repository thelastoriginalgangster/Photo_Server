#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

LOG_FILE="./logs.txt"
: > "$LOG_FILE"
CONTAINER_CMD=""

docker_setup() {
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
        CONTAINER_CMD="docker"

    elif command -v podman >/dev/null 2>&1 && podman info >/dev/null 2>&1; then
        CONTAINER_CMD="podman"
    else
        echo "Docker or podman is required to continue." 2>&1
        exit 1
    fi

    "$CONTAINER_CMD" compose version >/dev/null 2>&1 || {
        echo "Compose support for ($CONTAINER_CMD compose) is required." 2>&1
        exit 1
    echo "Compose found for $CONTAINER_CMD"
    }
}
# first-run config
first_run() {
    if [[ ! -s .env ]]; then
        echo "Creating .env"
        SECRET_KEY="$(openssl rand -hex 32)"
        printf "\n" >/dev/tty
        read -rsp "Choose an app password: " PASSWORD </dev/tty >/dev/tty 2>&1 
        echo "" >/dev/tty

        HASH="$(PASSWORD="$PASSWORD" "$CONTAINER_CMD" compose run --rm -T --no-deps -e PASSWORD photos \
            python -c 'import os; from werkzeug.security import generate_password_hash as g; print(g(os.environ["PASSWORD"]))')"
        {
            echo "SECRET_KEY=$SECRET_KEY"
            echo "APP_PASSWORD_HASH=${HASH//\$/\$\$}"
            echo "BUILT =false"
        } > .env
        chmod 600 .env
        echo ".env variables assigned"
    fi
   }

create_directories() {
    if [[ ! -d ./data ]]; then
        mkdir -p ./data
    fi    
    
    if [[ -d ./data/uploads && -d ./data/photos && -d ./data/thumbs && -d ./data/failed_uploads ]]; then
        echo "Container paths already created!"
    else
        mkdir -p ./data/{uploads,photos,thumbs,failed_uploads} && echo "Creating container paths"
        return 0
    fi
}
run_docker() {
    if grep -q 'BUILT=false' ./.env; then
        echo "Building container..." 
        "$CONTAINER_CMD" compose up -d --build && echo "Container successfully built" && sed -i 's/^BUILT=.*/BUILT=true/' ./.env
    else
        echo "Container already built: spinning it up..."
        "$CONTAINER_CMD" compose up -d && echo "Container is up"
    fi
}








STEPS=(
    "Checking dependencies:docker_setup"
    "Creating first-run runtimes:first_run"
    "Creating $CONTAINER_CMD directories:create_directories"
    "Starting/Building container (this may take a while)...:run_docker"
)


draw_progress_bar() {
    local current=$1
    local total=$2
    local desc=$3
    local w=30

    local p=$(( current * 100 / total ))
    local f=$(( current * w / total ))
    local empty=$(( w - f ))

    local bar_fill=$(printf "%${f}s" | tr ' ' '#')
    local bar_empty=$(printf "%${empty}s" | tr ' ' '-')
    
    printf "\r[%s%s] %3d%% | %-50s" "$bar_fill" "$bar_empty" "$p" "$desc"
}

run_installer() {
    local total=${#STEPS[@]}
    local count=0

    for entry in "${STEPS[@]}"; do
        local desc="${entry%%:*}"
        local func="${entry#*:}"

        draw_progress_bar "$count" "$total" "$desc"

        if ! "$func" >> "$LOG_FILE" 2>&1; then
            printf "\n\n[ERROR] Failed at: %s\nSee %s for full output.\n" "$desc" "$LOG_FILE"
            exit 1
        fi
        count=$((count + 1))
    done

    draw_progress_bar "$total" "$total" "Running @ http://localhost:${PORT:-5001}"
    echo ""
}

run_installer
cat logs.txt
