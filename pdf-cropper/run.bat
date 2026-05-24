@echo off
REM Sets up a local virtualenv (first run only), installs deps, and launches the app.
cd /d "%~dp0"

if not exist .venv (
  echo Creating virtual environment in .venv ...
  python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt

python app.py %*
