@echo off
echo संस्कृती संवर्धन मंडळ - Offline System v8
echo =====================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Install requirements
echo Installing required packages...
pip install -r requirements.txt

REM Create necessary directories
if not exist "instance" mkdir instance
if not exist "uploads" mkdir uploads
if not exist "temp_uploads" mkdir temp_uploads

echo.
echo Starting Organizational Management System...
echo.

REM Run the application
python organization_app.py

pause