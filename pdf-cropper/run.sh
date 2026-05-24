#!/usr/bin/env bash
# Sets up a local virtualenv (first run only), installs deps, and launches the app.
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creating virtual environment in .venv …"
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

exec python app.py "$@"
