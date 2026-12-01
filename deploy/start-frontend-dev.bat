@echo off
setlocal
cd /d "%~dp0..\frontend"
title WebFace - Frontend (Vite 5173)

if not exist "node_modules" (
    echo [1/2] Installing frontend dependencies ...
    call npm install --no-audit --no-fund
    if errorlevel 1 goto :fail
)

echo ==========================================
echo   Frontend: http://localhost:5173
echo   API proxy: /api -^> http://127.0.0.1:8001
echo   Press Ctrl+C to stop.
echo ==========================================
echo.

call npm run dev
pause
exit /b 0

:fail
echo.
echo [ERROR] npm install failed. Check that Node.js 18+ is installed.
pause
exit /b 1
