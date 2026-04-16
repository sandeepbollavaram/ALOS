#!/bin/bash
# ============================================================
# ALOS — Ubuntu/Linux One-Click Setup
# Run once:  chmod +x setup.sh && ./setup.sh
# ============================================================

set -e

echo ""
echo "================================================"
echo "  ALOS — Setup (Ubuntu / Linux)"
echo "  Personal & Professional AI System"
echo "================================================"
echo ""

echo "[1/5] Installing system packages..."
sudo apt-get update -q
sudo apt-get install -y \
    python3 python3-pip python3-venv \
    portaudio19-dev \
    espeak espeak-data libespeak1 \
    tesseract-ocr \
    ffmpeg git
echo "[OK] System packages installed."

echo ""
echo "[2/5] Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate
echo "[OK] Virtual environment ready. Activate: source venv/bin/activate"

echo ""
echo "[3/5] Installing Python packages..."
pip install --upgrade pip
pip install -r requirements.txt
echo "[OK] Python packages installed."

echo ""
echo "[4/5] Installing Ollama..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
fi
echo "[INFO] Pulling llama3 model..."
ollama pull llama3

echo ""
echo "[5/5] Setup complete!"
echo ""
echo "================================================"
echo "  Start ALOS:     python main.py"
echo "  Text mode:      python main.py --text"
echo "  Diagnostics:    python main.py --test"
echo "  (Activate venv first: source venv/bin/activate)"
echo "================================================"
echo ""
