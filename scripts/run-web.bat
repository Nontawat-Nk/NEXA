@echo off
setlocal

if /I "%~1"=="--check" (
  echo run-web.bat ok
  exit /b 0
)

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

cd /d "%ROOT%"
title NEXA WEB

where npm >nul 2>nul
if errorlevel 1 goto :missing_npm

if not exist "node_modules" (
  echo [NEXA WEB] Installing npm dependencies...
  call npm install
  if errorlevel 1 goto :failed
)

echo [NEXA WEB] Starting Next.js dev server on http://localhost:3000
call npm run dev:web
goto :eof

:missing_npm
echo [NEXA WEB] npm was not found in PATH.
goto :failed

:failed
echo.
echo [NEXA WEB] Startup failed.
pause
exit /b 1

