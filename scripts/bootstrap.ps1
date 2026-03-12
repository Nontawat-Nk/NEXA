$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\..\apps\api"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
  python -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -e ".[dev]"

Write-Host "API environment bootstrapped in apps/api/.venv."
Write-Host "Next steps:"
Write-Host "1. Copy ..\..\.env.example to ..\..\.env"
Write-Host "2. Run docker compose up -d db"
Write-Host "3. Activate the venv and run alembic upgrade head"
