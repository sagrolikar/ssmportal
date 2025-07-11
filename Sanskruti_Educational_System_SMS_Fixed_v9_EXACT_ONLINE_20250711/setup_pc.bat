@echo off
chcp 65001 >nul
title PC Setup - संस्कृती संवर्धन मंडळ

echo.
echo ==========================================
echo      PC Setup - First Time Installation
echo ==========================================
echo.

cd /d "%~dp0"

echo 🔧 Setting up system for first time use...
echo.

REM Check Python
echo Step 1: Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found!
    echo.
    echo Please download and install Python from:
    echo https://www.python.org/downloads/
    echo.
    echo ⚠️ IMPORTANT: Check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)
echo ✅ Python found

REM Create folders
echo.
echo Step 2: Creating system folders...
if not exist "instance" mkdir instance
if not exist "uploads" mkdir uploads
if not exist "temp_uploads" mkdir temp_uploads
if not exist "static\uploads" mkdir static\uploads
echo ✅ Folders created

REM Install packages
echo.
echo Step 3: Installing required packages...
echo This will take 2-3 minutes...
pip install flask flask-sqlalchemy flask-login pandas openpyxl werkzeug sqlalchemy
if errorlevel 1 (
    echo ❌ Package installation failed!
    echo Please check internet connection
    pause
    exit /b 1
)
echo ✅ Packages installed

echo.
echo ✅ Setup complete!
echo.
echo 📋 You can now start the system using:
echo    • run_system.bat (recommended)
echo    • setup_and_run.bat (full setup + run)
echo    • start.bat (quick start)
echo.
echo 🔐 Login credentials:
echo    admin / admin123 (full access)
echo    scshs / scshs123 (SCSHS school)
echo    scssv / scssv123 (SCSSV school)
echo.
pause