@echo off
title Fee Management System - Data Backup
echo.
echo ================================
echo   Data Backup Utility
echo   डेटा बॅकअप उपयोगिता
echo ================================
echo.

REM Create backup folder with timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do set mydate=%%c-%%a-%%b
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set mytime=%%a%%b
set datetime=%mydate%_%mytime%

echo Creating backup of database and settings...
echo डेटाबेस आणि सेटिंग्जचा बॅकअप तयार करत आहे...
echo.

REM Create backup directory
if not exist "Database_Backup_%datetime%" mkdir "Database_Backup_%datetime%"

REM Copy database and settings
copy "instance\school_fees.db" "Database_Backup_%datetime%\school_fees_backup.db" >nul 2>&1
copy "instance\school_settings.json" "Database_Backup_%datetime%\school_settings_backup.json" >nul 2>&1

REM Create restore instructions
echo # Database Restore Instructions > "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo # डेटाबेस रिस्टोर सूचना >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo. >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo To restore this backup: >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo हा बॅकअप रिस्टोर करण्यासाठी: >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo. >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo 1. Copy school_fees_backup.db to instance\school_fees.db >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo 2. Copy school_settings_backup.json to instance\school_settings.json >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo. >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"
echo Backup created on: %date% %time% >> "Database_Backup_%datetime%\RESTORE_INSTRUCTIONS.txt"

echo ✓ Backup created successfully!
echo ✓ बॅकअप यशस्वीरित्या तयार झाला!
echo.
echo Backup folder: Database_Backup_%datetime%
echo बॅकअप फोल्डर: Database_Backup_%datetime%
echo.
echo You can now copy this folder to Google Drive
echo आता हा फोल्डर Google Drive वर copy करू शकता
echo.
pause