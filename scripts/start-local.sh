#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "▶ Starting PostgreSQL via Docker Compose (if available)..."
if command -v docker >/dev/null 2>&1; then
  docker compose -f "$ROOT_DIR/docker-compose.yml" up -d postgres
  sleep 3
fi

echo "▶ Running migrations and idempotent seed..."
"$ROOT_DIR/scripts/seed.sh"

echo "▶ Starting FastAPI backend on http://localhost:8000 ..."
(cd "$ROOT_DIR/backend" && .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000) &
BACK_PID=$!

echo "▶ Starting Next.js frontend on http://localhost:3000 ..."
(cd "$ROOT_DIR/frontend" && npm run dev) &
FRONT_PID=$!

trap 'echo "Stopping services..."; kill $BACK_PID $FRONT_PID 2>/dev/null || true' EXIT INT TERM
wait
