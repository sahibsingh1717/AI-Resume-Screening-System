\
    @echo off
    setlocal
    title AI Resume Screening - Streamlit
    cd /d "%~dp0"

    echo ================================================
    echo       AI RESUME SCREENING - STREAMLIT
    echo ================================================
    echo.

    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python was not found. Install Python 3.10 or newer and enable "Add Python to PATH".
        pause
        exit /b 1
    )

    if not exist ".venv\Scripts\python.exe" (
        echo Creating virtual environment...
        python -m venv .venv
        if errorlevel 1 (
            echo ERROR: Could not create the virtual environment.
            pause
            exit /b 1
        )
    )

    echo Installing/checking project requirements...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if errorlevel 1 (
        echo ERROR: Could not upgrade pip.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Requirements installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )

    echo.
    echo Starting Streamlit...
    echo The app should open at http://localhost:8501
    echo.
    ".venv\Scripts\python.exe" -m streamlit run app.py
    pause
