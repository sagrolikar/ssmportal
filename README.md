# Sanskruti Educational System - SMS Fixed Version

## संस्कृती संवर्धन मंडळ - Educational Management System

### What's New in This Version (July 10, 2025)
✅ **SMS Sheet Filtering - Complete Fix**
- Class-wise downloads working (8वा, 9वा, 10वा वर्ग)
- Division-wise downloads added (8वा अ, 8वा ब, 9वा अ, etc.)
- Advanced filtering with dropdowns (वर्ग, तुकडी, परीक्षा प्रकार, चाचणी क्रमांक)
- All SMS sheets now in English format for SMS compatibility
- Preview functionality for filter selection

### Quick Start Instructions

#### For Windows:
1. Double-click `start.bat`
2. Browser will open automatically
3. Login with provided credentials

#### For Manual Start:
1. Install Python 3.7+
2. Install requirements: `pip install -r offline_requirements.txt`
3. Run: `python organization_app.py`
4. Open: http://localhost:5000

### Login Credentials
```
Admin Access:     admin / admin@123
SCSHS School:     scshs_user / school@123  
SCSSV Sainik:     scssv_user / sainik@123
JBS Junior:       jbs_user / junior@123
Santha Cultural:  santha_user / cultural@123
```

### System Features

#### 1. शिक्षण विभाग (Education Department)
- **विद्यार्थी व्यवस्थापन**: Student management with Excel upload/download
- **SMS शीट डाउनलोड**: Parent contact lists with marks (FIXED!)
- **परीक्षा व्यवस्थापन**: Exam management and result entry
- **उपस्थिती व्यवस्थापन**: Attendance tracking

#### 2. लेखा विभाग (Accounts Department) 
- **Fee Collection**: Complete fee management system
- **Receipt Generation**: Dual receipt printing
- **Reports**: Monthly and yearly collection reports
- **Student Management**: Add/edit student records

#### 3. SMS Sheet Features (NEW!)
- **Class Downloads**: Direct download for each class
- **Division Downloads**: Download by specific divisions
- **Advanced Filtering**: Filter by class, division, exam type, test number
- **English Format**: All sheets in English for SMS compatibility
- **Preview Function**: See filter selection before download

#### 4. Multi-Department Access
- SCSHS - श्री छत्रपति शिवाजी हायस्कूल
- SCSSV - श्री छत्रपति शाहू सैनिक विद्यालय  
- JBS - श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल
- SANTHA - संस्कृती संवर्धन मंडळ
- MES - मिलिनियम स्कूल

### Technical Details
- **Framework**: Flask with SQLAlchemy
- **Database**: SQLite (offline compatible)
- **Excel Support**: openpyxl for data import/export
- **Multi-language**: Marathi + English interface
- **Responsive Design**: Bootstrap-based UI

### File Structure
```
├── organization_app.py      # Main application
├── start.bat               # Windows startup script  
├── offline_requirements.txt # Python dependencies
├── templates/              # HTML templates
├── static/                # CSS, JS, images
├── instance/              # Database files
└── README.md              # This file
```

### Support
For technical support or questions about the system, refer to the documentation or contact the development team.

**Version**: SMS_Fixed_20250710
**Status**: Production Ready
**Last Updated**: July 10, 2025