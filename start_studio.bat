@echo off
title Anim Studio Launcher
cd /d "%~dp0"
if not exist "%~dp0backend\.venv\Scripts\python.exe" (
    echo Virtual environment not found. Running first-time team setup...
    call "%~dp0setup_team.bat"
)
echo Starting Anim Studio (http://127.0.0.1:8000)...
start "Anim Studio Server" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
timeout /t 3 >nul
start http://127.0.0.1:8000
