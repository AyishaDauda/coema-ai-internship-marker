#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "============================================================"
echo "  COEMA-AI - Internship Report Marking Assistant"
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

# 3. Hand off dependency sync, port selection, health-gated browser launch, and server start to Python
exec .venv/bin/python -u scripts/bootstrap_and_run.py
