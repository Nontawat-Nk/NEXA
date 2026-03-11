$ErrorActionPreference = "Stop"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\..'; npm run dev:web"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\..\apps\api'; uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

Write-Host "Web and API dev servers launched in separate PowerShell windows."

