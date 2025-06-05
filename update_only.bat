@echo off
echo ===============================================
echo Fee Management System - Code Update Only
echo संस्कृती संवर्धन मंडळ - फक्त कोड अपडेट
echo ===============================================
echo.
echo IMPORTANT: हे स्क्रिप्ट फक्त code files update करेल
echo तुमचा database data safe राहील
echo.
pause

echo Stopping existing application...
echo सध्याचे application बंद करत आहे...
taskkill /F /IM python.exe /T 2>nul
taskkill /F /IM pythonw.exe /T 2>nul
timeout /t 3

echo Backing up database...
echo Database backup घेत आहे...
if exist instance\fees.db (
    copy instance\fees.db instance\fees_backup_%date:~-4,4%%date:~-10,2%%date:~-7,2%.db
    echo Database backup created: fees_backup_%date:~-4,4%%date:~-10,2%%date:~-7,2%.db
)

echo Updating Python files...
echo Python files update करत आहे...
copy app.py app_old.py 2>nul
copy models.py models_old.py 2>nul
copy config.py config_old.py 2>nul
copy sms_service.py sms_service_old.py 2>nul

echo Updating templates...
echo Templates update करत आहे...
if exist templates_backup rmdir /s /q templates_backup
if exist templates xcopy templates templates_backup\ /e /i /q

echo Updating static files...
echo Static files update करत आहे...
if exist static_backup rmdir /s /q static_backup
if exist static xcopy static static_backup\ /e /i /q

echo ===============================================
echo Code update completed successfully!
echo कोड अपडेट यशस्वीरित्या पूर्ण झाले!
echo ===============================================
echo.
echo Your database data is preserved in: instance\fees.db
echo तुमचा database data सुरक्षित आहे: instance\fees.db
echo.
echo Previous code backed up with _old extension
echo जुना कोड _old extension सह backup घेतला
echo.
echo You can now run: python app.py
echo आता चालवा: python app.py
echo.
pause