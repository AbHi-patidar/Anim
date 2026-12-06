@echo off
title Anim Studio Team Setup
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0setup_team.ps1"
pause
