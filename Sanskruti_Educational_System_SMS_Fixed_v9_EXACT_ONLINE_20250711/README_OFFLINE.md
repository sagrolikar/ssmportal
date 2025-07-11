# संस्कृती संवर्धन मंडळ - Complete Offline System v9

## 🎯 Complete System Features

यह system बिल्कुल online system जैसा है और सभी features include करता है।

### ✅ Main Features:
- **Fee Management System** - Complete fee collection, receipts, reports
- **Student Management** - Excel upload/download, student records
- **Stock Management** - Department-wise stock records, Excel support  
- **Demand Management** - Item requests, approval workflow
- **Purchase Management** - SANTHA centralized purchase control
- **Academic Management** - Marks entry, grade calculation, SMS sheets
- **Multi-Department Access** - SCSHS, SCSSV, JBS, SANTHA, MES
- **User Authentication** - Role-based access control

## 🚀 Installation & Running

### Method 1: Complete Setup (Recommended)
```
1. Double-click: setup_pc.bat
2. Wait for installation to complete
3. Double-click: run_system.bat
```

### Method 2: Quick Setup
```
1. Double-click: setup_and_run.bat
```

### Method 3: Manual Installation
```
1. Install Python 3.8+ from python.org
2. Double-click: install_packages.bat
3. Double-click: start.bat
```

### Method 4: Command Line
```
pip install -r requirements.txt
python organization_app.py
```

## 🔐 Login Credentials

### Department Access:
- **admin / admin123** - Full system admin
- **scshs / scshs123** - SCSHS High School
- **scssv / scssv123** - SCSSV Sainik Vidyalaya  
- **jbs / jbs123** - JBS Junior School
- **santha / santha123** - SANTHA Cultural Dept
- **mes / mes123** - Millennium School

### Fee System Access:
- **admin / admin123** - Fee admin
- **table1 / table1123** - Counter 1
- **table2 / table2123** - Counter 2
- **table3 / table3123** - Counter 3

## 📁 File Structure

```
├── organization_app.py     # Main application file
├── app.py                  # Core Flask application  
├── models.py              # Database models
├── config.py              # Configuration settings
├── main.py                # Entry point
├── sms_service.py         # SMS functionality
├── requirements.txt       # Python dependencies
├── templates/             # HTML templates
├── static/                # CSS, JS, images
├── instance/              # Database files
├── uploads/               # File uploads
├── run_system.bat         # Main launcher
├── setup_pc.bat           # First-time setup
├── setup_and_run.bat      # Setup + run
├── install_packages.bat   # Package installer
└── start.bat              # Quick start
```

## 🌐 Access Information

- **URL:** http://localhost:5000
- **Database:** SQLite (local file)
- **Browser:** Auto-opens on startup
- **Port:** 5000 (can be changed if needed)

## 🔧 Troubleshooting

### Python Not Found:
1. Download from https://python.org
2. Check "Add Python to PATH" during install
3. Restart computer
4. Run setup_pc.bat again

### Packages Not Installing:
1. Check internet connection
2. Run as administrator
3. Use: pip install flask flask-sqlalchemy flask-login pandas openpyxl

### Port 5000 Busy:
1. Close other programs using port 5000
2. Or edit organization_app.py and change port to 5001

### Database Errors:
1. Delete instance/ folder
2. Restart system (auto-creates new database)

### Browser Not Opening:
1. Manually open: http://localhost:5000
2. Check if system started properly
3. Look for error messages in console

## 📊 System Status Indicators

### ✅ System Working When:
- Console shows "Server running on http://localhost:5000"
- Browser opens automatically 
- Login page appears
- Department cards visible on homepage
- Login with credentials works

### ❌ System Issues When:
- Console closes immediately
- Browser shows "can't connect"
- Login page doesn't load
- Python errors in console

## 💾 Backup & Data

### Database Location:
`instance/exact_online_copy.db`

### Backup Process:
1. Copy entire folder to backup location
2. Or copy instance/ folder only
3. To restore: replace instance/ folder

### Data Migration:
- From online: Export data → Import to offline
- To online: Export offline data → Import online

## 🎯 Success Checklist

Before using the system, verify:
- [ ] Python 3.8+ installed
- [ ] All packages installed successfully  
- [ ] System starts without errors
- [ ] Browser opens to localhost:5000
- [ ] Login page loads properly
- [ ] Department access works
- [ ] Fee management accessible
- [ ] Student management functional
- [ ] Excel upload/download works

## 📞 Support

### Common Commands:
```
# Check Python version
python --version

# Install packages manually
pip install flask flask-sqlalchemy flask-login pandas openpyxl

# Start system manually  
python organization_app.py

# Check if port is free
netstat -an | find "5000"
```

### System Requirements:
- **OS:** Windows 10/11
- **Python:** 3.8 or higher
- **RAM:** 2GB minimum
- **Storage:** 500MB free space
- **Internet:** Required for initial package installation only

## 🏆 Final Notes

यह system exact online system का replica है। Same interface, same functionality, same user experience। केवल database अलग है (SQLite बजाय PostgreSQL के)।

**Perfect for:** Schools और organizations जो online system जैसी functionality चाहते हैं अपने local PC पर।