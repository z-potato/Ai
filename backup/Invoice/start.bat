@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] venv not found. Please run setup.bat first.
    pause
    exit /b 1
)

set "PYTHONPATH=%~dp0"
set "PYTHONUTF8=1"

"venv\Scripts\python.exe" main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Program exited with an error. See logs\expense_manager.log
    pause
)
endlocal
