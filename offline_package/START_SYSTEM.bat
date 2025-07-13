@echo off
title संस्कृती संवर्धन मंडळ - Management System
color 0A

echo.
echo ==========================================
echo 🏛️ संस्कृती संवर्धन मंडळ
echo    Management System Starting...
echo ==========================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Please install Python from python.org
    echo.
    pause
    exit /b 1
)

echo ✅ Python found!
echo 🚀 Starting system...
echo.

:: Start the system
python start_simple.py

echo.
echo ⏹️ System stopped.
pause