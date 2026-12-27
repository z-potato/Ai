@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo 安装完成，请双击 start.bat。
pause
exit /b 0
:fail
echo 安装失败，请检查以上提示。
pause
exit /b 1
