#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
docker compose up -d db
cd apps/api

if [ ! -x ".venv/bin/python" ]; then
  echo "apps/api/.venv is missing. Run scripts/bootstrap.ps1 or create the venv manually."
  exit 1
fi

.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
