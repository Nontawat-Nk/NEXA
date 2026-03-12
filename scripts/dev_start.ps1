$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\.."
docker compose up -d db
Set-Location "apps\api"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
  throw "apps/api/.venv is missing. Run scripts/bootstrap.ps1 first."
}

& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
