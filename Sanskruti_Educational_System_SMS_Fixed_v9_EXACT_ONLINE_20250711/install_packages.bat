@echo off
chcp 65001 >nul
title Package Installation - संस्कृती संवर्धन मंडळ

echo.
echo ==========================================
echo      Package Installation - v9
echo ==========================================
echo.

REM Change to script directory
cd /d "%~dp0"

echo 🔍 Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found!
    echo.
    echo Please install Python 3.8+ from:
    echo https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

python --version
echo ✅ Python found!
echo.

echo 📦 Installing required packages...
echo.

REM Essential packages for the system
echo Installing Flask framework...
pip install flask==3.0.3 --quiet

echo Installing SQLAlchemy database...
pip install flask-sqlalchemy==3.1.1 --quiet

echo Installing authentication...
pip install flask-login==0.6.3 --quiet

echo Installing Excel support...
pip install pandas==2.2.2 openpyxl==3.1.5 --quiet

echo Installing utilities...
pip install werkzeug==3.0.3 sqlalchemy==2.0.34 --quiet

echo.
echo ✅ All packages installed successfully!
echo.
echo 🚀 You can now run the system using:
echo    • run_system.bat (recommended)
echo    • python organization_app.py
echo.
pause