#!/usr/bin/env bash
# Sets up a local virtualenv (first run only), installs deps, and launches the app.
# Calls the venv's interpreter directly (no `source activate`) so it keeps working
# even if this folder is moved or renamed after the venv was first created.
set -e
cd "$(dirname "$0")"

PY=.venv/bin/python

# (Re)create the venv if it's missing or its interpreter no longer runs.
if [ ! -x "$PY" ] || ! "$PY" --version >/dev/null 2>&1; then
  echo "Setting up virtual environment in .venv …"
  rm -rf .venv
  python3 -m venv .venv
fi

"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -r requirements.txt

exec "$PY" app.py "$@"
