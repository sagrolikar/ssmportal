# Windows Security Fix - Setup Guide

## Problem: Windows blocked .bat files
Windows Security is blocking batch (.bat) files. Use Python files instead.

## Solution Steps:

### 1. Extract Files
- Extract all files to a folder (e.g., C:\Sanskrit_System\)

### 2. Install Python (if needed)
- Download from: https://python.org/downloads/
- Install Python 3.8 or higher
- Make sure "Add to PATH" is checked

### 3. Setup System
Open Command Prompt in the folder and run:
```
python setup_offline.py
```

### 4. Start System
```
python run_offline.py
```

### 5. Access System
- Browser will open automatically
- If not, go to: http://localhost:5000

## Login Credentials:
- **KVK:** kvk_user / krishi@123
- **उद्यमिता:** udyamita_user / business@123  
- **Admin:** admin / admin@123
- **SCSHS:** scshs_user / school@123
- **SCSSV:** scssv_user / sainik@123
- **JBS:** jbs_user / junior@123
- **MES:** mes_user / millenium@123
- **SANTHA:** santha_user / cultural@123

## Alternative Method:
If Python commands don't work, try:
```
py setup_offline.py
py run_offline.py
```

## Features Working:
✅ All 8 Departments
✅ KVK Agricultural Center
✅ उद्यमिता Development Center
✅ Student Management
✅ Stock Management  
✅ Purchase Management
✅ Announcements
✅ Excel Import/Export
✅ Complete Offline System

## Troubleshooting:
- **Python not found:** Install Python from python.org
- **Port 5000 busy:** Close other applications using port 5000
- **Permission denied:** Run Command Prompt as Administrator