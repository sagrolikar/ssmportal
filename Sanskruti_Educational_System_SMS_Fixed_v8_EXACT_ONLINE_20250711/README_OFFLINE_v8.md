# संस्कृती संवर्धन मंडळ - Offline System v8 (Exact Online Replica)

## 🎯 विशेषताएं (Features)

### ✅ पूर्ण संगठनात्मक व्यवस्थापन
- 5 विभाग: SCSHS, SCSSV, JBS, SANTHA, MES
- विभागवार dashboard आणि access control
- Admin panel with complete management

### ✅ स्टॉक रिकॉर्ड व्यवस्थापन (Latest Addition)
- Excel upload functionality with Marathi headers
- Template download for stock items
- Individual department stock viewing
- Central stock monitoring (SANTHA department)
- Stock statistics and reporting

### ✅ मागणी व्यवस्थापन (Demand Management)
- विभागवार मागणी नोंदणी
- SANTHA approval workflow
- Priority-wise management
- Date tracking और status updates

### ✅ खरेदी व्यवस्थापन (Purchase Management)
- Purchase order generation (PO/2025/001 format)
- Supplier management
- GST calculation (18%)
- Status tracking (प्रलंबित/मंजूर/मिळालेले)

### ✅ शिक्षण विभाग Features
- Student management with Excel upload
- Marks entry system with validation
- SMS sheet generation with filtering
- Performance analytics
- Report card generation

### ✅ Complete Offline Capability
- SQLite database (no internet required)
- Local file storage
- Browser auto-launch
- Demo authentication system

## 🚀 Quick Start

### Method 1: Simple Run
1. Double-click `run_system.bat`
2. System will automatically install requirements and start
3. Browser will open at http://localhost:5000

### Method 2: Manual Installation
```bash
# Install Python packages
pip install -r requirements.txt

# Run the system
python organization_app.py
```

## 🔐 Demo Login Credentials

| Username | Password | Department | Access |
|----------|----------|------------|---------|
| admin | admin123 | ADMIN | Full system access |
| scshs | scshs123 | SCSHS | School management |
| scssv | scssv123 | SCSSV | School management |
| jbs | jbs123 | JBS | School management |
| santha | santha123 | SANTHA | Purchase committee |
| mes | mes123 | MES | School management |

## 📊 Stock Management Usage

### For Schools (SCSHS, SCSSV, JBS, MES):
1. Login with department credentials
2. Go to स्टॉक रेकॉर्ड tab
3. Click "Template Download करा" to get Excel format
4. Fill template with your stock items
5. Upload Excel file using "Excel Upload करा"
6. View uploaded stock using "स्टॉक बघा"

### For SANTHA (Central Monitoring):
1. Login with santha/santha123
2. Access all department stock data
3. Generate combined reports
4. Export to Excel for analysis

## 📁 File Structure
```
Sanskruti_Educational_System_SMS_Fixed_v8_EXACT_ONLINE_20250711/
├── organization_app.py          # Main application
├── requirements.txt             # Python dependencies
├── run_system.bat              # Windows startup script
├── templates/                  # HTML templates
├── static/                     # CSS, JS, images
├── instance/                   # SQLite database
├── uploads/                    # File uploads
└── temp_uploads/              # Temporary files
```

## 🔧 System Requirements
- Python 3.8 or higher
- Windows OS (for .bat files)
- Modern web browser
- 100MB free disk space

## 📈 New Features in v8
1. **Complete Stock Management System**
   - Excel upload with Marathi headers
   - Template generation
   - Department-wise stock tracking
   - Central monitoring dashboard

2. **Enhanced User Interface**
   - Improved navigation
   - Better error handling
   - Responsive design for all devices

3. **Database Improvements**
   - Optimized queries
   - Better data validation
   - Automated backup capabilities

## 🎯 Usage Instructions

### Stock Record Management:
1. **Template Download**: Get Excel template with proper Marathi headers
2. **Data Entry**: Fill वस्तूचे नाव, श्रेणी, संख्या, एकक, दर, etc.
3. **Upload**: Use drag-drop or file selection to upload Excel
4. **View**: See uploaded stock in organized table format
5. **Monitor**: SANTHA can view all departments' stock centrally

### Department Navigation:
- Each department has dedicated tabs: लेखा विभाग, शिक्षण विभाग, प्रशासन, स्टॉक रेकॉर्ड
- Role-based access ensures security
- Easy switching between different management modules

## 📞 Support
- System works completely offline
- No internet connection required after setup
- All data stored locally in SQLite database
- Easy backup and restore capabilities

## 🔄 Updates from Online Version
This offline v8 system includes ALL features from the online version:
- Latest stock management implementation
- Enhanced UI components
- Complete database schema
- All templates and static files
- Exact functionality replication

---
**संस्कृती संवर्धन मंडळ** | Offline Educational Management System v8