@echo off
setlocal

cd /d "%~dp0"

py -3 -m venv .venv
if errorlevel 1 (
    echo Python 3.10 or newer could not be found.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo Setup complete. Double-click launch_app.bat to open the analyzer.
pause
