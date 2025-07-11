@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Debug Mode

echo.
echo ==========================================
echo  संस्कृती संवर्धन मंडळ - Debug Mode
echo ==========================================
echo.

REM Change to script directory
cd /d "%~dp0"

echo 🔍 Running diagnostic tests...
echo.

python test_startup.py

echo.
echo Debug session completed.
pause