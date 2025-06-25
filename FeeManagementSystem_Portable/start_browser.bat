@echo off
title संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम
color 0A
echo.
echo ================================================================
echo        संस्कृती संवर्धन मंडळ फी व्यवस्थापन सिस्टम
echo           Fee Management System Starting...
echo ================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python नाही सापडले! Please install Python 3.8+
    echo Download from: https://python.org
    echo.
    pause
    exit /b 1
)

echo [INFO] Python detected. Installing requirements...
pip install -r requirements.txt >nul 2>&1

echo [INFO] Starting Fee Management System...
echo [INFO] Browser will open automatically in 3 seconds...
echo.

REM Start Python app in background and open browser
start /b python main.py
timeout /t 3 /nobreak >nul
start "" "http://localhost:5000"

echo ================================================================
echo   System is running! Browser should open automatically.
echo   If not, manually open: http://localhost:5000
echo.
echo   Default Login:
echo   - Admin: admin / admin123
echo   - Tables: table1, table2, table3 / 123
echo.
echo   Close this window to stop the system.
echo ================================================================
echo.
pause