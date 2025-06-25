# Fee Management System - Complete Data Package
## संस्कृती संवर्धन मंडळ - संपूर्ण डेटा पॅकेज

### 📁 Current Data Included / सध्याचा डेटा समाविष्ट

**Database Summary:**
- **Total Students**: 1,796 विद्यार्थी
- **Total Receipts**: 30 पावत्या  
- **Total Collection**: ₹8,46,050.00
- **Database Size**: 200KB

### 🗂️ Folder Contents / फोल्डर सामग्री

```
FeeManagementSystem_WithData/
├── instance/                    (Your actual data / आपला वास्तविक डेटा)
│   ├── school_fees.db          (Main database / मुख्य डेटाबेस)
│   └── school_settings.json    (School info / शाळा माहिती)
├── backup_data.bat             (Create backup / बॅकअप तयार करा)
├── restore_data.bat            (Restore backup / बॅकअप रिस्टोर करा)
├── start_application.bat       (Run app / अॅप चालवा)
├── app.py, models.py, etc.     (Application files)
├── templates/                  (HTML templates)
└── static/                     (CSS, JS files)
```

### 📋 How to Use with Google Drive / Google Drive सह कसे वापरावे

#### Method 1: Complete Backup (Recommended)
1. **Download & Extract** this package
2. **Run backup_data.bat** to create timestamped backup
3. **Copy backup folder** to Google Drive
4. **Use anywhere** - extract and restore when needed

#### Method 2: Direct Copy
1. **Upload entire folder** to Google Drive
2. **Download when needed** on any computer
3. **Run start_application.bat** to use immediately

### 🔄 Backup & Restore Process / बॅकअप आणि रिस्टोर प्रक्रिया

#### Creating Backup:
1. Double-click `backup_data.bat`
2. Creates folder: `Database_Backup_YYYY-MM-DD_HHMM`
3. Copy this folder to Google Drive
4. Your data is now portable!

#### Restoring Backup:
1. Copy backup folder from Google Drive
2. Run `restore_data.bat`
3. Select backup folder to restore
4. Data automatically restored to `instance/`

### 💾 Data Security / डेटा सुरक्षा

**Important Files to Backup:**
- `instance/school_fees.db` - All student & fee data
- `instance/school_settings.json` - School configuration

**Auto-backup Features:**
- Timestamped backup folders
- Automatic current data backup before restore
- Restore instructions included in each backup

### 🌐 Online vs Offline / ऑनलाइन विरुद्ध ऑफलाइन

**This Package**: Complete offline application with your data
**Online Package**: Launcher that connects to live server

Choose based on your needs:
- **Offline**: Full control, no internet needed after setup
- **Online**: Always updated, access from anywhere

### 📞 Support / सहाय्य

**Login Credentials:**
- Table1: `table1` / `table123`
- Table2: `table2` / `table123`  
- Table3: `table3` / `table123`
- Admin: `admin` / `password123`

**Troubleshooting:**
- Ensure Python 3.8+ installed
- Run as Administrator if permission issues
- Check antivirus doesn't block .bat files

---
**Data Backup Created**: June 25, 2025  
**Total Records**: 1,796 students, 30 receipts, ₹8,46,050 collection  
**Developed by**: @Shitalkumar Joshi CVR Lab SSM