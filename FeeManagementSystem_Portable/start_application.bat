@echo off
title Fee Management System - संस्कृती संवर्धन मंडळ
echo.
echo ================================
echo   Fee Management System
echo   संस्कृती संवर्धन मंडळ
echo ================================
echo.
echo Starting application...
echo Application will open in your default browser
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed on this system
    echo Please install Python 3.8 or higher from https://python.org
    pause
    exit /b 1
)

REM Install required packages
echo Installing required packages...
pip install flask flask-sqlalchemy flask-login openpyxl pandas weasyprint twilio gunicorn werkzeug psycopg2-binary xlsxwriter email-validator pyjwt oauthlib flask-dance 2>nul

REM Create instance directory if it doesn't exist
if not exist "instance" mkdir instance

REM Start the Flask application
echo.
echo Starting Flask server...
start "" python main.py

REM Wait for server to start
timeout /t 3 /nobreak >nul

REM Open application in default browser
echo Opening application in browser...
start "" http://localhost:5000

echo.
echo Application is now running!
echo Access it at: http://localhost:5000
echo.
echo Default Login Credentials:
echo Table1: username=table1, password=table123
echo Table2: username=table2, password=table123  
echo Table3: username=table3, password=table123
echo Admin: username=admin, password=password123
echo.
echo To stop the application, close this window or press Ctrl+C
echo.
pause