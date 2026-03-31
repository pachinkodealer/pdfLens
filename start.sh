#!/usr/bin/env bash
set -e

echo ""
echo " ================================================"
echo "  pdfLens -- PDF to CSV Converter"
echo " ================================================"
echo ""

# ── Check Python ──────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo " [ERROR] python3 not found. Install Python 3.11+ first."
  exit 1
fi
echo " [OK] Python found."

# ── Check .env ────────────────────────────────────
if [ ! -f .env ]; then
  cp .env.example .env
  echo " [SETUP] Created .env — add your OPENAI_API_KEY and re-run."
  exit 1
fi
echo " [OK] .env file found."

# ── Virtual environment ───────────────────────────
if [ ! -d venv ]; then
  echo " [SETUP] Creating virtual environment..."
  python3 -m venv venv
fi
source venv/bin/activate

# ── Dependencies ─────────────────────────────────
echo " [SETUP] Installing dependencies..."
pip install --prefer-binary -r requirements.txt --quiet
echo " [OK] Dependencies ready."

mkdir -p exports

echo ""
echo " Starting pdfLens..."
echo " API:  http://localhost:8000"
echo " App:  http://localhost:8501"
echo " Press Ctrl+C to stop."
echo ""

# Start API in background
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!
sleep 2

# Open browser (Mac/Linux)
if command -v xdg-open &>/dev/null; then
  xdg-open http://localhost:8501 &
elif command -v open &>/dev/null; then
  open http://localhost:8501 &
fi

# Start frontend (foreground)
python -m streamlit run frontend/app.py --server.port 8501

# Cleanup on exit
kill $API_PID 2>/dev/null
