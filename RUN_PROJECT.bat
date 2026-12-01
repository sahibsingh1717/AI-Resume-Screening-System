@echo off
setlocal
title AI Resume Screening - One Click Launcher
cd /d "%~dp0"
if not exist "app.py" goto failed
if not exist "requirements.txt" goto failed
if exist ".venv\Scripts\python.exe" goto install
echo Creating Python environment...
py -3.11 -m venv .venv
if not errorlevel 1 goto install
python -m venv .venv
if errorlevel 1 goto failed
:install
echo Checking and installing dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist ".env" if exist ".env.example" copy /y ".env.example" ".env" >nul
if not defined YOUTH4WORK_ENABLED set "YOUTH4WORK_ENABLED=true"
if not defined REMOTIVE_ENABLED set "REMOTIVE_ENABLED=true"
echo Starting application at http://localhost:8501
echo Keep this window open. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m streamlit run app.py --server.headless=false --server.address=localhost --server.port=8501 --browser.gatherUsageStats=false
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or startup failed. Check the error above, Python installation and internet connection.
pause
exit /b 1
