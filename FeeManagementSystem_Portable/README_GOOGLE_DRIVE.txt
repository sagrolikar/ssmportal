================================================================
   संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम
   Fee Management System - Google Drive Ready Version
================================================================

🚀 QUICK START (तुरंत सुरुवात):

1. "start_browser.bat" फाइल वर double-click करा
2. System automatically browser मध्ये open होईल
3. Login करा आणि वापर सुरू करा!

================================================================

📋 SYSTEM REQUIREMENTS:
- Windows 10/11
- Python 3.8+ (Auto-download होईल जर नसेल तर)
- Internet connection (पहिल्या वेळी packages install करण्यासाठी)

================================================================

🔑 DEFAULT LOGIN DETAILS:
- Admin User:     username = admin,    password = admin123
- Table 1 User:   username = table1,   password = 123
- Table 2 User:   username = table2,   password = 123  
- Table 3 User:   username = table3,   password = 123

================================================================

📁 IMPORTANT FILES:
- start_browser.bat      → Main application launcher
- main.py               → Python startup file (alternative)
- app.py                → Main application code
- instance/             → Database और settings folder
- templates/            → Web pages
- static/               → CSS, JS, uploads
- Complete_Student_Template.xlsx → Excel upload template

================================================================

✅ FEATURES:
✓ Student Management (विद्यार्थी व्यवस्थापन)
✓ Fee Collection with Receipt Printing
✓ A4 Format Side-by-side Receipts
✓ Excel Import/Export
✓ Reports & Analytics
✓ SMS Notifications (Twilio integration)
✓ Multi-user Support (Admin + 3 Tables)
✓ Backup/Restore Data
✓ Marathi Language Support

================================================================

🔧 MANUAL SETUP (जर bat file काम नाही करत):

1. Python install करा: https://python.org/downloads
2. This folder मध्ये command prompt open करा
3. Type: pip install -r requirements.txt
4. Type: python main.py
5. Browser मध्ये जा: http://localhost:5000

================================================================

📊 RECEIPT NUMBERING:
- Regular Fees: NIY0001, NIY0002, NIY0003...
- Package Fees: PKG0001, PKG0002, PKG0003...
- Online Payments: Separate serial numbers for bank reconciliation

================================================================

💾 DATA BACKUP:
- All student data automatically saved in instance/school_fees.db
- Settings saved in instance/school_settings.json
- Can export/import Excel data
- Compatible with online Replit version

================================================================

🆘 SUPPORT:
- Contact your system administrator
- Check README.md for detailed instructions
- All data stored locally - no internet required after setup

================================================================

⚠️ IMPORTANT NOTES:
- Keep instance/ folder safe - contains all your data
- Regular backup recommended
- Don't delete .db files
- Compatible with Google Drive storage
- Can run from USB drive

================================================================
Created: June 25, 2025
Version: Windows Ready - Google Drive Compatible
================================================================