@echo off
title Fee Management System - Data Restore
echo.
echo ================================
echo   Data Restore Utility
echo   डेटा रिस्टोर उपयोगिता
echo ================================
echo.

echo This script will restore database from backup
echo हा स्क्रिप्ट बॅकअप मधून डेटाबेस रिस्टोर करेल
echo.
echo Available backup folders:
echo उपलब्ध बॅकअप फोल्डर्स:
dir /AD /B Database_Backup_* 2>nul

echo.
set /p backup_folder="Enter backup folder name: "

if not exist "%backup_folder%" (
    echo Error: Backup folder not found!
    echo त्रुटी: बॅकअप फोल्डर मिळाला नाही!
    pause
    exit /b 1
)

echo.
echo Restoring data from %backup_folder%...
echo %backup_folder% मधून डेटा रिस्टोर करत आहे...

REM Create instance directory if it doesn't exist
if not exist "instance" mkdir instance

REM Backup current data before restore
if exist "instance\school_fees.db" (
    copy "instance\school_fees.db" "instance\school_fees_old.db" >nul 2>&1
    echo ✓ Current database backed up as school_fees_old.db
)

REM Restore database and settings
copy "%backup_folder%\school_fees_backup.db" "instance\school_fees.db" >nul 2>&1
copy "%backup_folder%\school_settings_backup.json" "instance\school_settings.json" >nul 2>&1

echo.
echo ✓ Data restored successfully!
echo ✓ डेटा यशस्वीरित्या रिस्टोर झाला!
echo.
echo You can now start the application
echo आता आपण application सुरू करू शकता
echo.
pause