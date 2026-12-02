
@echo off
title Craft Stock Launcher

cd /d "%~dp0"

echo =================================
echo       CRAFT STOCK LAUNCHER
echo =================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Expected: %CD%\.venv\Scripts\python.exe
    pause
    exit /b 1
)

if not exist "desktop_app\main.py" (
    echo ERROR: desktop_app\main.py not found!
    pause
    exit /b 1
)

echo Starting Craft Stock...
echo.

".venv\Scripts\python.exe" -m desktop_app.main

echo.
echo Craft Stock has closed.
pause
