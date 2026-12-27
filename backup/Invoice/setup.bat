@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH. Install Python 3.9+ first.
    pause
    exit /b 1
)

echo Using Python:
python --version
echo.

if not exist "venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment ...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create venv.
        pause
        exit /b 1
    )
) else (
    echo [1/3] venv already exists, skip.
)

echo [2/3] Upgrading pip ...
"venv\Scripts\python.exe" -m pip install --upgrade pip --quiet

echo [3/3] Installing requirements ...
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Dependency installation failed. Check your network.
    pause
    exit /b 1
)

echo.
echo Done. Now run start.bat to launch the app.
pause
endlocal
