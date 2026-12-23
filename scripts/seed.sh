#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/backend"

PYTHON_BIN="python3"
if [[ -x ".venv/bin/python" ]]; then
  PYTHON_BIN=".venv/bin/python"
fi

echo "▶ Applying Alembic migrations..."
"$PYTHON_BIN" -m alembic upgrade head

echo "▶ Seeding enterprise companies, roles, users, and ERP fixtures..."
"$PYTHON_BIN" -m app.db.seed
echo "✓ Database ready."
