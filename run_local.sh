#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "============================================================"
echo "  COEMA-AI — Internship Report Marking Assistant"
echo "============================================================"
echo ""

# 1. Check Python 3.10+
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 was not found."
  echo "  macOS:  brew install python@3.11  (or download from https://www.python.org/downloads/)"
  echo "  Ubuntu: sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip"
  exit 1
fi

if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"; then
  echo "[ERROR] Python 3.10 or newer is required (found: $(python3 --version))."
  exit 1
fi

# 2. Create virtual environment if missing
if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Creating isolated Python virtual environment (.venv)..."
  python3 -m venv .venv
else
  echo "[1/4] Using existing virtual environment (.venv)."
fi

# 3. Install dependencies when requirements.txt changes
REQ_HASH=$(.venv/bin/python -c "import hashlib; print(hashlib.sha256(open('requirements.txt','rb').read()).hexdigest())")
OLD_HASH=""
[ -f ".venv/.req_hash" ] && OLD_HASH=$(cat ".venv/.req_hash")

if [ "$REQ_HASH" != "$OLD_HASH" ]; then
  echo "[2/4] Installing required Python libraries (first run takes ~1-2 min)..."
  .venv/bin/python -m pip install --upgrade pip --quiet
  .venv/bin/python -m pip install -r requirements.txt
  echo "$REQ_HASH" > .venv/.req_hash
else
  echo "[2/4] All Python libraries are already up to date."
fi

# 4. Prepare .env if missing
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "[3/4] Created .env from .env.example (you can also set API keys in the Web UI)."
else
  echo "[3/4] Found existing .env configuration."
fi

# Optional Tesseract OCR check (non-blocking)
if ! command -v tesseract >/dev/null 2>&1; then
  echo "[INFO] Tesseract OCR not detected. Digital PDF/DOCX reports work normally."
  echo "       To scan photographed log sheets/appraisals, install Tesseract:"
  echo "         macOS:  brew install tesseract"
  echo "         Ubuntu: sudo apt-get install -y tesseract-ocr tesseract-ocr-eng"
fi

HOST="127.0.0.1"
[ -n "${CODESPACES:-}" ] && HOST="0.0.0.0"

echo "[4/4] Starting COEMA-AI at http://localhost:8000 ..."
echo "      Press Ctrl+C to stop."
echo ""

# Open browser automatically on desktop macOS/Linux (skip inside Codespaces/headless SSH)
if [ -z "${CODESPACES:-}" ] && [ -z "${SSH_CONNECTION:-}" ]; then
  if command -v open >/dev/null 2>&1; then
    (sleep 3 && open "http://localhost:8000") >/dev/null 2>&1 &
  elif command -v xdg-open >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
    (sleep 3 && xdg-open "http://localhost:8000") >/dev/null 2>&1 &
  fi
fi

exec .venv/bin/python -m uvicorn app.main:app --host "$HOST" --port 8000
