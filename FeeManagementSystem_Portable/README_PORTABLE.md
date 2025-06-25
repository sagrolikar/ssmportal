# Fee Management System - Portable Edition
## संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम

### Quick Start Guide / त्वरित सुरुवात

#### For Windows:
1. Double-click `start_application.bat`
2. Application will automatically open in your default browser
3. Access at: http://localhost:5000

#### For Mac/Linux:
1. Double-click `start_application.sh` or run from terminal
2. Application will automatically open in your default browser
3. Access at: http://localhost:5000

### Default Login Credentials / मूलभूत लॉगिन माहिती

- **Table1**: username=`table1`, password=`table123`
- **Table2**: username=`table2`, password=`table123`
- **Table3**: username=`table3`, password=`table123`
- **Admin**: username=`admin`, password=`password123`

### System Requirements / सिस्टम आवश्यकता

- Python 3.8 or higher
- Internet connection (for initial setup only)
- Modern web browser (Chrome, Firefox, Edge, Safari)
- 100MB free disk space

### Features / वैशिष्ट्ये

✓ Student fee collection with dual receipt printing
✓ Online payment tracking with UTR numbers
✓ Comprehensive reporting with Excel export
✓ User login tracking for all transactions
✓ SMS notifications for receipts
✓ Multi-user access (Table1, Table2, Table3, Admin)
✓ Settings access restricted to Admin only
✓ Professional A5 receipt format
✓ Bank reconciliation reports

### Folder Structure / फोल्डर रचना

```
FeeManagementSystem_Portable/
├── start_application.bat (Windows starter)
├── start_application.sh (Mac/Linux starter)
├── main.py (Application entry point)
├── app.py (Main Flask application)
├── models.py (Database models)
├── config.py (Configuration)
├── templates/ (HTML templates)
├── static/ (CSS, JS, uploads)
├── instance/ (Database & settings - auto-created)
├── requirements.txt (Python dependencies)
└── README_PORTABLE.md (This file)
```

### Troubleshooting / समस्या निवारण

**Python not found:**
- Install Python from https://python.org
- Ensure Python is added to system PATH

**Port already in use:**
- Close any other applications using port 5000
- Restart the application

**Browser doesn't open automatically:**
- Manually open http://localhost:5000 in your browser

### Data Backup / डेटा बॅकअप

Important files to backup:
- `instance/database.db` (All your data)
- `instance/school_settings.json` (School information)

### Support / सहाय्य

For technical support, contact the system administrator.

---
**Developed by:** @Shitalkumar Joshi CVR Lab SSM
**Version:** Production Ready - June 2025