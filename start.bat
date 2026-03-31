@echo off
title pdfLens Launcher
color 0A

echo.
echo  ================================================
echo   pdfLens -- PDF to CSV Converter
echo  ================================================
echo.

:: ── Check Python ─────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo  [ERROR] Python not found.
        echo  Please install Python from https://www.python.org/downloads/
        echo  Make sure to check "Add Python to PATH" during installation.
        echo.
        pause
        exit /b 1
    )
    set PYTHON=py
) else (
    set PYTHON=python
)

echo  [OK] Python found.

:: ── Check .env ───────────────────────────────────
if not exist .env (
    if exist .env.example (
        copy .env.example .env >nul
        echo  [SETUP] Created .env from .env.example
        echo.
        echo  !! ACTION REQUIRED !!
        echo  Open the .env file and add your OpenAI API key:
        echo     OPENAI_API_KEY=sk-...your-key-here...
        echo.
        notepad .env
        echo  Press any key once you have saved your API key...
        pause >nul
    ) else (
        echo  [ERROR] .env file not found.
        pause
        exit /b 1
    )
)

echo  [OK] .env file found.

:: ── Create virtual environment ───────────────────
if not exist venv\ (
    echo  [SETUP] Creating virtual environment...
    %PYTHON% -m venv venv
    echo  [OK] Virtual environment created.
)

:: ── Activate venv ────────────────────────────────
call venv\Scripts\activate.bat

:: ── Install dependencies ─────────────────────────
echo  [SETUP] Installing dependencies (first run may take a minute)...
pip install --prefer-binary -r requirements.txt --quiet
echo  [OK] Dependencies installed.

:: ── Create exports dir ───────────────────────────
if not exist exports\ mkdir exports

echo.
echo  Starting pdfLens...
echo  ------------------------------------------------
echo   API:      http://localhost:8000
echo   App:      http://localhost:8501
echo  ------------------------------------------------
echo  Close this window to stop pdfLens.
echo.

:: ── Start API in background ──────────────────────
start "pdfLens API" /min cmd /c "call venv\Scripts\activate.bat && python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000"

:: ── Wait for API to be ready ─────────────────────
timeout /t 3 /nobreak >nul

:: ── Open browser ─────────────────────────────────
start "" http://localhost:8501

:: ── Start frontend (foreground — closing this closes the app) ──
python -m streamlit run frontend/app.py --server.port 8501

pause
