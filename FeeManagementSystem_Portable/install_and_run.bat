@echo off
title Fee Management System - One-Click Setup
cls
echo.
echo ================================
echo   Fee Management System
echo   संस्कृती संवर्धन मंडळ
echo ================================
echo   Portable Setup Assistant
echo ================================
echo.

REM Create Chrome shortcut on desktop with custom icon
echo Creating desktop shortcut...

REM Create VBS script to create shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > CreateShortcut.vbs
echo sLinkFile = "%USERPROFILE%\Desktop\Fee Management System.lnk" >> CreateShortcut.vbs
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> CreateShortcut.vbs
echo oLink.TargetPath = "%~dp0start_application.bat" >> CreateShortcut.vbs
echo oLink.WorkingDirectory = "%~dp0" >> CreateShortcut.vbs
echo oLink.Description = "Fee Management System - संस्कृती संवर्धन मंडळ" >> CreateShortcut.vbs
echo oLink.IconLocation = "%ProgramFiles%\Google\Chrome\Application\chrome.exe,0" >> CreateShortcut.vbs
echo oLink.Save >> CreateShortcut.vbs

REM Execute VBS script and clean up
cscript CreateShortcut.vbs >nul 2>&1
del CreateShortcut.vbs >nul 2>&1

echo Desktop shortcut created successfully!
echo.
echo Setup complete! You can now:
echo 1. Use the desktop shortcut "Fee Management System"
echo 2. Or double-click start_application.bat in this folder
echo.
echo The application will automatically open in your browser.
echo.
pause