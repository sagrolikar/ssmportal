@echo off
echo फी व्यवस्थापन सिस्टम सुरू करत आहे...
echo.

REM Install required packages if not already installed
pip install flask flask-sqlalchemy flask-login werkzeug openpyxl pandas xlsxwriter

echo.
echo सिस्टम सुरू केले...
echo ब्राउझरमध्ये जा: http://localhost:5000
echo.
echo बंद करण्यासाठी Ctrl+C दाबा
echo.

python main.py