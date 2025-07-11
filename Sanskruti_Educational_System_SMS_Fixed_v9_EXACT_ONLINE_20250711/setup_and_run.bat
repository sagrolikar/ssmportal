@echo off
chcp 65001 >nul
title Setup और Run - संस्कृती संवर्धन मंडळ v9

echo.
echo ==========================================
echo     Setup और Run - Complete System v9
echo ==========================================
echo.

REM Change to script directory
cd /d "%~dp0"

echo 🔧 Step 1: Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not installed!
    echo.
    echo कृपया Python install करा:
    echo https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)
echo ✅ Python OK

echo.
echo 🔧 Step 2: Creating directories...
if not exist "instance" mkdir instance
if not exist "uploads" mkdir uploads
if not exist "temp_uploads" mkdir temp_uploads
if not exist "static\uploads" mkdir static\uploads
echo ✅ Directories OK

echo.
echo 🔧 Step 3: Installing packages...
pip install flask flask-sqlalchemy flask-login pandas openpyxl werkzeug --quiet
echo ✅ Packages OK

echo.
echo 🔧 Step 4: Starting system...
echo.
echo 🌐 System will start at: http://localhost:5000
echo 👥 Login credentials:
echo    admin / admin123 (Full access)
echo    scshs / scshs123 (SCSHS school)
echo    scssv / scssv123 (SCSSV school)
echo.
echo ▶️ Starting in 3 seconds...
timeout /t 3 /nobreak >nul

python organization_app.py

echo.
echo System stopped.
pause