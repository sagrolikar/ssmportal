@echo off
echo ================================================
echo Fee Management System - PC Setup
echo संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम
echo ================================================
echo.

echo Installing required packages...
echo आवश्यक packages install करत आहे...
pip install Flask==2.3.3
pip install Flask-SQLAlchemy==3.0.5
pip install Flask-Login==0.6.3
pip install Werkzeug==2.3.7
pip install openpyxl==3.1.2
pip install pandas==2.1.1
pip install xlsxwriter==3.1.9
pip install weasyprint==60.0
pip install twilio==8.10.0
pip install PyJWT==2.8.0
pip install email-validator==2.0.0

echo.
echo Setup complete! Starting the application...
echo सेटअप पूर्ण! Application start करत आहे...
echo.
echo Navigate to: http://localhost:5000
echo ब्राउजर मध्ये जा: http://localhost:5000
echo.
python main.py
pause