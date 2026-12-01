@echo off
setlocal
cd /d "%~dp0..\frontend"
title WebFace - Build frontend

echo [1/3] Installing frontend dependencies ...
call npm install --no-audit --no-fund
if errorlevel 1 goto :fail

echo [2/3] Building with Vite ...
call npm run build
if errorlevel 1 goto :fail

echo [3/3] Generating static\dist\index.html ...
cd ..
set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" set "VPY=.venv\Scripts\python3.exe"
if not exist "%VPY%" (
    echo [ERROR] .venv not found. Run deploy\setup.bat first.
    goto :fail
)
"%VPY%" deploy\make_index.py
if errorlevel 1 goto :fail

echo.
echo ==========================================
echo   Build finished: static\dist\index.html
echo   Serve static\dist with Nginx (see DEPLOY.md)
echo ==========================================
pause
exit /b 0

:fail
echo.
echo [ERROR] Build failed.
pause
exit /b 1
