@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Setup & Installation
color 0A

echo.
echo ==========================================
echo  संस्कृती संवर्धन मंडळ - Offline Setup
echo ==========================================
echo.

echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Please install Python 3.8+ first.
    echo    Download from: https://www.python.org/downloads/
    pause
    exit /b 1
) else (
    echo ✅ Python found
)

echo.
echo [2/5] Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ✅ Virtual environment already exists
)

echo.
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo ✅ Virtual environment activated

echo.
echo [4/5] Installing required packages...
echo Installing Flask and dependencies...
pip install --quiet flask flask-login werkzeug pandas openpyxl
if errorlevel 1 (
    echo ❌ Package installation failed!
    pause
    exit /b 1
) else (
    echo ✅ All packages installed successfully
)

echo.
echo [5/5] Creating necessary directories...
if not exist "uploads" mkdir uploads
if not exist "templates" mkdir templates
if not exist "static" mkdir static
echo ✅ Directories created

echo.
echo ==========================================
echo  ✅ Setup completed successfully!
echo ==========================================
echo.
echo Ready to run the application!
echo Use 'run_offline.bat' to start the system.
echo.
pause