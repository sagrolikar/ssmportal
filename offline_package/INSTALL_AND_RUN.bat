@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Educational Management System

echo ================================================================
echo 🏛️  संस्कृती संवर्धन मंडळ - Educational Management System
echo ================================================================
echo.
echo 🔧 Starting automatic installation and setup...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Please install Python 3.8+ first.
    echo 📥 Download from: https://python.org
    echo.
    pause
    exit /b 1
)

echo ✅ Python found!
echo.

REM Install requirements
echo 📦 Installing required packages...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ⚠️  Package installation had issues, but continuing...
    echo.
) else (
    echo ✅ Packages installed successfully!
    echo.
)

REM Create instance directory
if not exist "instance" mkdir instance
echo ✅ Database directory ready!

echo.
echo 🚀 Starting Sanskruti Educational System...
echo 📍 System will open in your browser automatically
echo ⚠️  DO NOT close this window - it runs the system
echo.
echo 🏫 All 8 Departments Available:
echo    • ADMIN (admin/admin123)
echo    • SCSHS (scshs_user/scshs123) 
echo    • SCSSV (scssv_user/scssv123)
echo    • JBS (jbs_user/jbs123)
echo    • MES (mes_user/mes123)
echo    • SANTHA (santha_user/santha123)
echo    • KVK (kvk_user/krishi123)
echo    • UDYAMITA (udyamita_user/business123)
echo.
echo ================================================================

REM Start the system
python start_system.py

echo.
echo 👋 System stopped. Press any key to exit...
pause >nul