#!/usr/bin/env bash
set -euo pipefail

PROFILE="${1:-Core}"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$SCRIPT_DIR"
case "$PROFILE" in
  Core|Dashboard|Observability|Full) ;;
  *) echo "Usage: ./setup.sh [Core|Dashboard|Observability|Full]" >&2; exit 2 ;;
esac

echo "============================================================"
echo " FlagForge Setup & Health Verification ($PROFILE profile)"
echo "============================================================"

if ! command -v docker >/dev/null 2>&1; then
    echo "Error: Docker is not installed or not on PATH." >&2
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    echo "Error: Docker Engine is unavailable. Start Docker Desktop or the local Docker service." >&2
    exit 1
fi

PYTHON=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
fi
if [ -z "$PYTHON" ]; then
    echo "Error: Python 3 is required to generate secure local secrets." >&2
    exit 1
fi
if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
    echo "Error: Python 3.11 or newer is required to generate secure local secrets." >&2
    exit 1
fi
"$PYTHON" scripts/ensure_env.py --env-file .env --example .env.example

docker compose config --quiet

echo "Starting FlagForge services without deleting existing volumes..."
case "$PROFILE" in
  Core) docker compose up --build -d ;;
  Dashboard) docker compose --profile dashboard up --build -d ;;
  Observability) docker compose --profile observability up --build -d ;;
  Full) docker compose --profile dashboard --profile observability up --build -d ;;
esac

API_BINDING="$(docker compose port api 8000 | head -n 1)"
API_PORT="${API_BINDING##*:}"
if [ -z "$API_PORT" ] || [ "$API_PORT" = "$API_BINDING" ]; then
    echo "Could not determine the published API port from Docker Compose." >&2
    exit 1
fi
echo "Polling FlagForge API health at http://localhost:${API_PORT}/api/v1/healthz..."
MAX_RETRIES=30
COUNT=0
until curl -fsS "http://localhost:${API_PORT}/api/v1/healthz" >/dev/null 2>&1; do
    COUNT=$((COUNT + 1))
    if [ "$COUNT" -ge "$MAX_RETRIES" ]; then
        echo "API health check timed out. Inspect 'docker compose ps -a' and 'docker compose logs api'." >&2
        exit 1
    fi
    echo "Waiting for API... ($COUNT/$MAX_RETRIES)"
    sleep 2
done

echo "FlagForge API is healthy. Existing named volumes were preserved."
if [ "$PROFILE" = "Dashboard" ] || [ "$PROFILE" = "Full" ]; then
    WEB_BINDING="$(docker compose port web 3000 | head -n 1)"
    WEB_PORT="${WEB_BINDING##*:}"
    echo "Web UI: http://localhost:${WEB_PORT}"
fi
echo "API Docs: http://localhost:${API_PORT}/api/v1/docs"
if [ "$PROFILE" = "Observability" ] || [ "$PROFILE" = "Full" ]; then
    echo "OTel Collector: http://localhost:4318"
fi
