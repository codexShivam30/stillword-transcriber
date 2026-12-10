@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python was not found. Install Python 3.10 or later, then run this file again.
    pause
    exit /b 1
  )
  if not exist ".venv\Scripts\python.exe" python -m venv .venv
) else (
  if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
)

if not exist ".venv\Scripts\python.exe" (
  echo Could not create the Python environment.
  pause
  exit /b 1
)

if not exist ".venv\.requirements-installed" (
  echo Installing Stillword requirements. This may take a few minutes...
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Dependency installation failed. Check your internet connection and Python installation.
    pause
    exit /b 1
  )
  echo ready>.venv\.requirements-installed
)

echo Starting Stillword at http://127.0.0.1:8000
start "Stillword" http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000
pause
