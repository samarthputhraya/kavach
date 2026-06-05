#!/usr/bin/env bash
# ===== Kavach launcher (macOS / Linux) — run: bash run_kavach.sh =====
cd "$(dirname "$0")" || exit 1
echo "Kavach starting up. First run installs packages."

PY=python3
command -v "$PY" >/dev/null 2>&1 || PY=python

if [ ! -f ".venv/bin/activate" ]; then
  echo "[1/3] Creating virtual environment..."
  "$PY" -m venv .venv
fi

echo "[2/3] Installing requirements (first time only)..."
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null 2>&1
pip install -r requirements.txt

echo "[3/3] Launching Kavach in your browser..."
streamlit run app.py
