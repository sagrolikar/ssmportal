@echo off
echo संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम
echo Setting up Fee Management System...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    pause
    exit /b 1
)

echo Installing required packages...
pip install flask==3.0.3
pip install flask-sqlalchemy==3.1.1
pip install flask-login==0.6.3
pip install twilio==9.2.4
pip install werkzeug==3.0.4
pip install openpyxl==3.1.5
pip install pandas==2.2.2
pip install xlsxwriter==3.2.0

echo.
echo Starting Fee Management System...
echo Open your browser and go to: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo.

python main.py
pause