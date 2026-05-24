@echo off
REM Sets up a local virtualenv (first run only), installs deps, and launches the app.
REM Calls the venv's interpreter directly (no `activate`) so a moved/renamed folder
REM still works.
cd /d "%~dp0"

set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
  echo Setting up virtual environment in .venv ...
  python -m venv .venv
)

"%PY%" -m pip install -q --upgrade pip
"%PY%" -m pip install -q -r requirements.txt

"%PY%" app.py %*
