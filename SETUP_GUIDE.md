# संस्कृती संवर्धन मंडळ - Offline Setup Guide
## July 15, 2025 - Crash Prevention System

### 🚀 QUICK START (Recommended)

1. **Extract** the tar.gz file to any folder
2. **Double-click** `run.bat` file
3. **Wait** for automatic setup and browser opening
4. **Access** the system at: `http://localhost:5000`

### 📋 Login Credentials

| Department | Username | Password |
|------------|----------|----------|
| ADMIN | admin | admin123 |
| SCSHS | scshs | scshs123 |
| SCSSV | scssv | scssv123 |
| JBS | jbs | jbs123 |
| MES | mes | mes123 |
| SANTHA | santha | santha123 |
| KVK | kvk | krishi123 |
| उद्यमिता | udyamita | business123 |

### 🎯 Special Features

#### SCSSV होस्टल स्टॉक व्यवस्थापन:
- 18 demo students (S001-S018)
- Complete Marathi item categories
- Size selection for clothing items
- Stock availability checking
- Distribution tracking
- Automatic "stock नाही" alerts

### 🔧 Manual Setup (If run.bat fails)

1. Install Python 3.8+ from python.org
2. Open Command Prompt in extracted folder
3. Run: `pip install Flask werkzeug`
4. Run: `python offline_complete_app.py`
5. Open browser: `http://localhost:5000`

### 📁 File Structure

```
Sanskruti_Educational_System_Offline_v2025/
├── offline_complete_app.py      # Main application
├── run.bat                      # Auto setup script
├── requirements_offline.txt     # Python packages
├── SETUP_GUIDE.md              # This guide
├── templates/
│   ├── offline_index.html      # Login page
│   └── offline_dashboard.html  # Dashboard
└── sanskruti_educational.db    # SQLite database (auto-created)
```

### 🛠️ Troubleshooting

**Problem: Python not found**
- Download Python from python.org
- During installation, check "Add Python to PATH"

**Problem: Permission denied**
- Right-click run.bat → "Run as administrator"

**Problem: Port 5000 busy**
- Close other applications using port 5000
- Or restart computer

**Problem: Browser doesn't open**
- Manually visit: http://localhost:5000

### 💾 Database

- Uses SQLite database (no server required)
- Database file: `sanskruti_educational.db`
- Automatically created on first run
- Contains demo students and user accounts

### 🔒 Security Features

- Password hashing for all user accounts
- Session management
- SQL injection prevention
- Error handling to prevent crashes

### 📱 System Requirements

- Windows 7/8/10/11
- Python 3.8 or higher
- 50MB free disk space
- 512MB RAM minimum

### 🆘 Support

If you face any issues:
1. Check Python installation
2. Ensure internet connection for initial package download
3. Try running as administrator
4. Check Windows firewall settings

### 🎉 Success Indicators

✅ Database initialized successfully!
✅ System ready!
🌐 Browser opened automatically
📌 Manual URL: http://localhost:5000

---
**Developed by Shitalkumar Joshi SSM CVR Lab**  
**Version: Offline 2025 | Database: SQLite**