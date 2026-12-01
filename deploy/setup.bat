@echo off
setlocal
cd /d "%~dp0.."
title WebFace - Setup

echo ==========================================
echo   WebFace - one-click setup (Windows)
echo ==========================================
echo.

REM ---------- 1. locate Python 3.9 - 3.11 ----------
set "PYTHON="
where py >nul 2>nul
if not errorlevel 1 (
    py -3.11 -c "import sys" >nul 2>nul && set "PYTHON=py -3.11"
    if not defined PYTHON py -3.10 -c "import sys" >nul 2>nul && set "PYTHON=py -3.10"
    if not defined PYTHON py -3.9 -c "import sys" >nul 2>nul && set "PYTHON=py -3.9"
)
if not defined PYTHON (
    python -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3,9) and sys.version_info[:2] <= (3,11) else 1)" >nul 2>nul
    if not errorlevel 1 set "PYTHON=python"
)
if not defined PYTHON (
    echo [ERROR] Python 3.9 - 3.11 was not found.
    echo         Download from https://www.python.org/downloads/
    echo         Do NOT use Python 3.12+ with Django 4.2 on this project.
    pause
    exit /b 1
)
echo [OK] Using: %PYTHON%

REM ---------- 2. create virtual environment ----------
set "VPY=.venv\Scripts\python.exe"
if exist "%VPY%" goto :venv_ready
set "VPY=.venv\Scripts\python3.exe"
if exist "%VPY%" goto :venv_ready

echo [1/4] Creating virtual environment in .venv ...
%PYTHON% -m venv .venv
if errorlevel 1 goto :fail

set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" set "VPY=.venv\Scripts\python3.exe"
if not exist "%VPY%" goto :fail

:venv_ready
if not exist ".env" (
    if exist "deploy\env.default" (
        echo [*] Creating default .env for local Ollama ...
        copy /y "deploy\env.default" ".env" >nul
    )
)

echo [2/4] Installing Python dependencies ...
rem For an offline machine, see "Appendix: offline wheels" in DEPLOY.md,
rem then replace the next line with:
rem   "%VPY%" -m pip install --no-index --find-links wheels -r deploy\requirements-deploy.txt
"%VPY%" -m pip install --upgrade pip
"%VPY%" -m pip install -r deploy\requirements-deploy.txt
if errorlevel 1 goto :fail

echo [3/4] Applying database migrations ...
"%VPY%" manage.py migrate
if errorlevel 1 goto :fail

echo [4/4] Collecting Django static files ...
"%VPY%" manage.py collectstatic --noinput
if errorlevel 1 goto :fail

echo.
echo ==========================================
echo   Setup finished.
echo   1^) copy .env.example to .env and edit it
echo   2^) run deploy\start-all.bat
echo   3^) open http://localhost:5173
echo ==========================================
pause
exit /b 0

:fail
echo.
echo [ERROR] Setup failed. See the messages above.
pause
exit /b 1
