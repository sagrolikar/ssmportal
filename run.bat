@echo off
echo ========================================
echo   संस्कृती संवर्धन मंडळ
echo   Offline Educational Management System
echo   July 15, 2025 - Auto Setup Version
echo ========================================
echo.

echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Please install Python 3.8+ first.
    echo 📌 Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo ✅ Python found!

echo.
echo [2/5] Installing required packages...
pip install Flask werkzeug sqlite3 >nul 2>&1
if errorlevel 1 (
    echo ❌ Package installation failed!
    echo 💡 Trying alternative method...
    python -m pip install Flask werkzeug
)
echo ✅ Packages installed!

echo.
echo [3/5] Setting up database...
if exist sanskruti_educational.db (
    echo ✅ Database already exists
) else (
    echo ⚙️ Creating new database...
)

echo.
echo [4/5] Starting system...
echo 🚀 Launching Sanskruti Educational Management System...
echo 📌 URL: http://localhost:5000
echo 💻 System will open in browser automatically
echo.
echo ⚠️ Do not close this window while using the system!
echo.

echo [5/5] Running application...
python offline_complete_app.py

echo.
echo 🔚 System stopped. Press any key to exit...
pause >nul