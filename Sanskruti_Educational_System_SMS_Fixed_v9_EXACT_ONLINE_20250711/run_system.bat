@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Exact Online Copy v9

echo.
echo ==========================================
echo  संस्कृती संवर्धन मंडळ - Exact Online Copy v9
echo ==========================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is installed
echo 🔍 Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found!
    echo.
    echo Please install Python 3.8+ from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

python --version
echo ✅ Python found!
echo.

REM Create necessary directories
echo 📁 Creating directories...
if not exist "instance" mkdir instance
if not exist "uploads" mkdir uploads  
if not exist "temp_uploads" mkdir temp_uploads
if not exist "static\uploads" mkdir static\\uploads
echo ✅ Directories created!
echo.

REM Install requirements
echo 📦 Installing packages...
echo This may take a few minutes on first run...
pip install -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 (
    echo ❌ Package installation failed!
    echo.
    echo Please check your internet connection and try again
    echo Or manually run: pip install -r requirements.txt
    pause
    exit /b 1
)
echo ✅ Packages installed!
echo.

echo 🚀 Starting exact online copy...
echo.
echo 📋 This is EXACT COPY of online system:
echo    • Same interface as online
echo    • Same functionality
echo    • Same department structure
echo    • Same login system
echo.
echo Press Ctrl+C to stop the server
echo Browser will open automatically...
echo.

REM Run the application
python app.py

echo.
echo System stopped.
pause