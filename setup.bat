@echo off
:: ============================================================
:: ALOS — Windows One-Click Setup
:: Double-click or run from Command Prompt
:: ============================================================

echo.
echo  ================================================
echo    ALOS — Setup (Windows)
echo    Personal ^& Professional AI System
echo  ================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://python.org
    pause & exit /b 1
)
echo [OK] Python found.

echo.
echo [1/4] Installing Python packages...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause & exit /b 1
)
echo [OK] Python packages installed.

echo.
echo [2/4] Checking Ollama...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Ollama not found.
    echo           Download: https://ollama.com/download
    echo           Then run: ollama pull llama3
) else (
    echo [OK] Ollama found.
    echo [INFO] Pulling llama3 model...
    ollama pull llama3
)

echo.
echo [3/4] Checking Tesseract OCR...
tesseract --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] Tesseract not found (needed for Week 7 screen monitor).
    echo        Download: https://github.com/UB-Mannheim/tesseract/wiki
) else (
    echo [OK] Tesseract found.
)

echo.
echo [4/4] Setup complete!
echo.
echo  ================================================
echo    Start ALOS:     python main.py
echo    Text mode:      python main.py --text
echo    Diagnostics:    python main.py --test
echo  ================================================
echo.
pause
