@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Setting up the local Python environment...
    py -3 -m venv .venv
    if errorlevel 1 (
        echo Python 3.10 or newer could not be found.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

start "" "http://localhost:8504"
".venv\Scripts\python.exe" -m streamlit run ".\portfolio_research_analyzer.py" --server.headless true --server.port 8504

pause
