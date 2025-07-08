@echo off
echo ========================================
echo    Sanskruti Samvardhan Mandal
echo    Multi-Server Startup Script
echo ========================================
echo.

echo Starting Organizational Website (Port 5000)...
start "Organization Server" cmd /k "python organization_app.py"

echo Waiting 3 seconds...
timeout /t 3 /nobreak > nul

echo Starting Fee Management System (Port 5001)...
start "Fee Management Server" cmd /k "python fee_app_standalone.py"

echo.
echo ========================================
echo    Both Servers Started!
echo ========================================
echo.
echo Organizational Website: http://localhost:5000
echo Fee Management System:  http://localhost:5001
echo.
echo Press any key to open browsers...
pause > nul

echo Opening browsers...
start http://localhost:5000
timeout /t 2 /nobreak > nul
start http://localhost:5001

echo.
echo Setup Complete!
echo Press any key to exit...
pause > nul