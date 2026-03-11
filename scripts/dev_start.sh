#!/usr/bin/env bash
set -euo pipefail

npm run dev:web &
WEB_PID=$!

cd apps/api
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
API_PID=$!

trap 'kill $WEB_PID $API_PID' EXIT
wait
