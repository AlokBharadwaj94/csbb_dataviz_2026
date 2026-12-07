#!/usr/bin/env bash
# Creates a Python virtual environment in .venv and installs requirements.txt
# Run once from anywhere:  bash setup_venv.sh
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
echo ""
echo "Done. Activate with:  source .venv/bin/activate"
