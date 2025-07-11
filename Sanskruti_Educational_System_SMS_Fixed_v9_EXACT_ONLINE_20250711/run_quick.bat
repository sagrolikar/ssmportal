@echo off
chcp 65001 >nul
title संस्कृती संवर्धन मंडळ - Quick Start v9

echo.
echo ==========================================
echo    संस्कृती संवर्धन मंडळ - Quick Start v9
echo ==========================================
echo.
echo 🚀 Starting system with simplified launcher...
echo.

REM Change to script directory
cd /d "%~dp0"

REM Run quick start
python quick_start.py

echo.
echo Session ended.
pause