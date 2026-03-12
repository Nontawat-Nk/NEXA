@echo off
setlocal

if /I "%~1"=="--check" (
  call "%~dp0run-api.bat" --check || exit /b 1
  call "%~dp0run-worker.bat" --check || exit /b 1
  call "%~dp0run-web.bat" --check || exit /b 1
  echo start-all.bat ok
  exit /b 0
)

echo Launching NEXA development stack in three terminals...
start "NEXA API" cmd /k call "%~dp0run-api.bat"
timeout /t 2 >nul
start "NEXA WORKER" cmd /k call "%~dp0run-worker.bat"
timeout /t 1 >nul
start "NEXA WEB" cmd /k call "%~dp0run-web.bat"

echo.
echo Open:
echo - Web:  http://localhost:3000
echo - API:  http://localhost:8000/docs
echo.
echo If API or worker fails immediately, install Python 3.11+ first.
exit /b 0
