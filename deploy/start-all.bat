@echo off
setlocal
title WebFace - Launcher

echo Starting backend and frontend in separate windows ...
start "WebFace Backend (8001)" cmd /k "%~dp0start-backend.bat"
timeout /t 3 /nobreak >nul
start "WebFace Frontend (5173)" cmd /k "%~dp0start-frontend-dev.bat"
timeout /t 6 /nobreak >nul
start "" http://localhost:5173

echo.
echo Both services were launched. Close their windows to stop them.
timeout /t 3 /nobreak >nul
exit /b 0
