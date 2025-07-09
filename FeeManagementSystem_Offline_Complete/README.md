# संस्कृती संवर्धन मंडळ - Educational Management System (Offline)

## Complete Offline Package for PC

This is a standalone, offline educational management system that runs completely on your PC without any internet connection required.

## Features

✅ **Complete Offline Operation**
- No internet connection needed after setup
- SQLite database for local data storage
- All features work locally

✅ **Student Management**
- Excel file upload for bulk student data import
- Student database with search and filter
- Excel download functionality
- Bilingual interface (English/Marathi)

✅ **Multi-Department System**
- SCSHS (संस्कृती चंद्रशेखर सामाजिक हायस्कूल)
- SCSSV (संस्कृती चंद्रशेखर सैनिक विद्यालय)
- JBS (जूनियर बेसिक स्कूल)
- SANTHA (सांस्कृतिक विभाग)
- ADMIN (प्रशासकीय विभाग)

✅ **User Authentication**
- Department-wise login system
- Demo credentials provided
- Secure password handling

## System Requirements

- Windows 7/8/10/11
- Python 3.7 or higher
- 200MB free disk space
- 4GB RAM minimum

## Installation & Setup

### Method 1: Quick Start (Recommended)

1. Extract the downloaded .tar.gz file
2. Double-click `start.bat`
3. Wait for automatic installation and browser opening
4. System will be ready to use!

### Method 2: Manual Installation

1. Extract files to desired folder
2. Open Command Prompt in the folder
3. Run: `pip install -r requirements.txt`
4. Run: `python organization_app_offline.py`
5. Open browser to: http://localhost:5000

## Demo Login Credentials

| Username | Password | Department |
|----------|----------|------------|
| admin    | admin123 | ADMIN      |
| scshs    | scshs123 | SCSHS      |
| scssv    | scssv123 | SCSSV      |
| jbs      | jbs123   | JBS        |
| santha   | santha123| SANTHA     |

## How to Use

### 1. Student Data Upload
- Login with any credentials
- Go to "विद्यार्थी व्यवस्थापन" (Student Management)
- Click "Excel Upload"
- Select your Excel file with student data
- Upload and verify data

### 2. Student Management
- View all uploaded students
- Search by name or roll number
- Download Excel reports
- Filter by class/department

### 3. Excel Download
- Go to Student Management page
- Click "Excel Download" button
- File will be saved with timestamp
- Contains all student data with bilingual headers

## Excel File Format

Your Excel file should contain columns like:
- Roll No / रोल नंबर
- Name / नाव
- Class / वर्ग
- Father Name / वडील नाव
- Mobile / मोबाइल
- Address / पत्ता
- Caste / जात
- Village / गाव

## Data Storage

- All data is stored in `sanskruti_education.db` (SQLite database)
- Uploaded Excel files are processed and stored in `temp_uploads/`
- No data is sent to external servers
- Complete privacy and security

## Troubleshooting

### Browser doesn't open automatically?
- Manually open: http://localhost:5000

### Python not found error?
- Install Python from: https://python.org
- Select "Add Python to PATH" during installation

### Port 5000 already in use?
- Close other applications using port 5000
- Or restart your computer

### Excel upload not working?
- Check file format (.xlsx or .xls)
- Ensure file size is under 10MB
- Check if file has proper column headers

## Support

- System runs completely offline
- No technical support needed online
- All features are self-contained
- Database backups automatically handled

## File Structure

```
FeeManagementSystem_Offline_Complete/
├── organization_app_offline.py    # Main application
├── templates/                     # HTML templates
│   ├── main_dashboard.html
│   ├── login.html
│   ├── student_management.html
│   └── upload_students.html
├── requirements.txt               # Python dependencies
├── start.bat                     # Windows startup script
├── README.md                     # This file
├── sanskruti_education.db        # SQLite database (created on first run)
└── temp_uploads/                 # Temporary file storage
```

## Version Information

- Version: 2.0 (Offline Complete)
- Release Date: July 2025
- Compatible with: Windows PC
- Database: SQLite (Local)
- Framework: Flask (Python)

---

© 2025 संस्कृती संवर्धन मंडळ | Complete Offline Educational Management System