@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Windows Startup Fix

echo ================================================================
echo 🏛️  संस्कृती संवर्धन मंडळ - Educational Management System
echo ================================================================
echo.
echo 🔧 Windows Command Fix Applied
echo ✅ Python packages successfully installed (as shown in image)
echo.

REM Set proper environment
set PYTHONPATH=%cd%
set FLASK_APP=offline_organization_app.py
set FLASK_ENV=development

echo 📦 Packages already installed successfully!
echo 🗄️ Setting up database...

REM Create instance directory and database
if not exist "instance" mkdir instance
python -c "import sqlite3; conn = sqlite3.connect('instance/organization_offline.db'); conn.close(); print('✅ Database ready!')"

echo.
echo 🚀 Starting system with Python direct execution...
echo 📍 Opening browser at http://localhost:5000
echo ⚠️  Keep this window open while using the system
echo.
echo 🏫 Login Credentials:
echo    Admin: admin / admin123
echo    SCSHS: scshs_user / scshs123
echo    SANTHA: santha_user / santha123
echo    KVK: kvk_user / krishi123
echo    UDYAMITA: udyamita_user / business123
echo.
echo ================================================================

REM Start browser after 3 seconds
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:5000"

REM Run the Flask application directly
python -c "
import sys
import os
sys.path.insert(0, os.getcwd())

# Import the Flask app
from offline_organization_app import app, init_database

# Initialize database
print('Initializing database...')
init_database()
print('Database initialized successfully!')

# Start the application
print('Starting Flask server...')
app.run(host='0.0.0.0', port=5000, debug=False)
"

echo.
echo 👋 System stopped. Press any key to exit...
pause >nul