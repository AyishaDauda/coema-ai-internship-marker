@echo off
setlocal
title COEMA-AI - Local Launcher

echo ============================================================
echo   COEMA-AI - Internship Report Marking Assistant
echo ============================================================
echo.

cd /d "%~dp0"

set "PY_CMD="
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :py_found

py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD goto :py_found

echo [ERROR] Python 3.10 or newer was not found on this PC.
echo.
echo   1. Download Python 3.11 from: https://www.python.org/downloads/
echo   2. IMPORTANT: Tick "Add python.exe to PATH" during installation.
echo   3. Double-click run_local.bat again.
echo.
pause
exit /b 1

:py_found
if exist ".venv\Scripts\python.exe" goto :venv_ready
echo [1/4] Creating isolated Python virtual environment in .venv ...
%PY_CMD% -m venv .venv
if errorlevel 1 goto :venv_fail
goto :run_app

:venv_ready
echo [1/4] Using existing virtual environment in .venv.

:run_app
".venv\Scripts\python.exe" -u scripts\bootstrap_and_run.py
if errorlevel 1 (
    echo.
    echo [ERROR] COEMA-AI exited with an error. See the message above.
)
echo.
pause
exit /b 0

:venv_fail
echo [ERROR] Failed to create virtual environment.
echo.
pause
exit /b 1
