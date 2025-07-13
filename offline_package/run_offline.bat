@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Offline System
color 0B

echo.
echo ==========================================
echo  🌟 संस्कृती संवर्धन मंडळ
echo  Central Management System - Offline
echo ==========================================
echo.

echo Starting system...
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ❌ Virtual environment not found!
    echo Please run 'setup_offline.bat' first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if main application file exists
if not exist "offline_organization_app.py" (
    echo ❌ Application file not found!
    echo Please ensure all files are extracted properly.
    pause
    exit /b 1
)

echo ✅ Starting Flask application...
echo 🌐 Server will start at: http://localhost:5000
echo 🚀 Browser will open automatically...
echo.
echo ==========================================
echo  Department Login Credentials:
echo ==========================================
echo  Admin:     admin / admin@123
echo  SCSHS:     scshs_user / school@123
echo  SCSSV:     scssv_user / sainik@123
echo  JBS:       jbs_user / junior@123
echo  MES:       mes_user / millenium@123
echo  SANTHA:    santha_user / cultural@123
echo  KVK:       kvk_user / krishi@123
echo  उद्यमिता:    udyamita_user / business@123
echo ==========================================
echo.
echo 🔥 Press Ctrl+C to stop the server
echo.

REM Start the application
python offline_organization_app.py

echo.
echo Application stopped.
pause