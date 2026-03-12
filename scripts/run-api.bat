@echo off
setlocal

if /I "%~1"=="--check" (
  echo run-api.bat ok
  exit /b 0
)

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "APP_DIR=%ROOT%\apps\api"
set "VENV_DIR=%APP_DIR%\.venv"
set "PYTHON_EXE=%VENV_DIR%\Scripts\python.exe"
set "PYTHON_CMD="

cd /d "%APP_DIR%"
title NEXA API

call :ensure_py311
if errorlevel 1 goto :failed

if exist "%PYTHON_EXE%" (
  "%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 11) else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [NEXA API] Existing venv is not Python 3.11+, recreating...
    rmdir /s /q "%VENV_DIR%"
  )
)

if not exist "%PYTHON_EXE%" (
  echo [NEXA API] Creating virtual environment with %PYTHON_CMD%...
  %PYTHON_CMD% -m venv "%VENV_DIR%"
  if errorlevel 1 goto :failed
)

call "%VENV_DIR%\Scripts\activate.bat"
if errorlevel 1 goto :failed

echo [NEXA API] Installing backend dependencies...
python -m pip install --upgrade pip
if errorlevel 1 goto :failed
python -m pip install -e .
if errorlevel 1 goto :failed

echo [NEXA API] Starting FastAPI on http://localhost:8000
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
goto :eof

:ensure_py311
python3.13.exe -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=python3.13.exe"
  exit /b 0
)

python3.11.exe -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=python3.11.exe"
  exit /b 0
)

py -3.13 -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=py -3.13"
  exit /b 0
)

py -3.11 -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=py -3.11"
  exit /b 0
)

echo [NEXA API] Python 3.13 or 3.11 was not found.
exit /b 1

:failed
echo.
echo [NEXA API] Startup failed.
pause
exit /b 1
