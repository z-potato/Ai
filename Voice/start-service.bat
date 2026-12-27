@echo off
cd /d "%~dp0.."
python -m Voice serve --port 8766
if errorlevel 1 pause
