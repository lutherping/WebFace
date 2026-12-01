@echo off
setlocal
cd /d "%~dp0.."
title WebFace - Backend (Daphne 8001)

set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" set "VPY=.venv\Scripts\python3.exe"
if not exist "%VPY%" (
    echo [ERROR] .venv not found. Run deploy\setup.bat first.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist "deploy\env.default" (
        echo [*] Creating default .env for local Ollama ...
        copy /y "deploy\env.default" ".env" >nul
    )
)

echo ==========================================
echo   Backend: http://0.0.0.0:8001
echo   WebSocket: ws://0.0.0.0:8001/ws/...
echo   Press Ctrl+C to stop.
echo ==========================================
echo.

"%VPY%" -m daphne -b 0.0.0.0 -p 8001 prisonFaceSystem.asgi:application
pause
