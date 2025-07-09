@echo off
echo ========================================
echo   संस्कृती संवर्धन मंडळ
echo   Educational Management System
echo ========================================
echo.

echo Installing Python packages...
pip install -r requirements.txt

echo.
echo Starting server...
echo आपला browser automatically open होईल...
echo.

python organization_app_offline.py

pause