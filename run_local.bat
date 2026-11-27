@echo off
setlocal EnableDelayedExpansion
title COEMA-AI — Local Launcher

echo ============================================================
echo   COEMA-AI — Internship Report Marking Assistant
echo ============================================================
echo.

cd /d "%~dp0"

:: 1. Locate Python 3.10+
set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found on this PC.
    echo.
    echo   1. Download Python 3.11 from: https://www.python.org/downloads/
    echo   2. IMPORTANT: Tick "Add python.exe to PATH" during installation.
    echo   3. Double-click run_local.bat again.
    echo.
    pause
    exit /b 1
)

%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.10 or newer is required.
    %PY_CMD% --version
    echo Please install Python 3.11 from https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: 2. Create isolated virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating isolated Python virtual environment ^(.venv^)...
    %PY_CMD% -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Using existing virtual environment ^(.venv^).
)

:: 3. Install or update dependencies only when requirements.txt changes
set "REQ_HASH="
for /f "usebackq delims=" %%H in (`".venv\Scripts\python.exe" -c "import hashlib; print(hashlib.sha256(open('requirements.txt','rb').read()).hexdigest())"`) do set "REQ_HASH=%%H"
set "OLD_HASH="
if exist ".venv\.req_hash" set /p OLD_HASH=<".venv\.req_hash"

if not "%REQ_HASH%"=="%OLD_HASH%" (
    echo [2/4] Installing required Python libraries ^(first run takes ~1-2 min^)...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies. Check your internet connection and retry.
        pause
        exit /b 1
    )
    echo %REQ_HASH%>".venv\.req_hash"
) else (
    echo [2/4] All Python libraries are already up to date.
)

:: 4. Prepare .env template if missing
if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [3/4] Created .env from .env.example ^(you can also set API keys in the Web UI^).
    )
) else (
    echo [3/4] Found existing .env configuration.
)

:: Optional OCR check (non-blocking)
where tesseract >nul 2>nul
if %errorlevel% neq 0 (
    echo [INFO] Tesseract OCR not detected on PATH.
    echo        Digital PDF/DOCX reports work normally. To enable OCR for photographed
    echo        log sheets/appraisals, run: winget install UB-Mannheim.TesseractOCR
)

echo [4/4] Starting COEMA-AI at http://127.0.0.1:8000 ...
echo       Keep this window open while marking. Press Ctrl+C to stop.
echo.

:: Open browser automatically after server boots
start "" /b cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000"

".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
