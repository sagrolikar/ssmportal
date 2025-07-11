# संस्कृती संवर्धन मंडळ - Exact Online Copy v9

## 🎯 **EXACT ONLINE REPLICA**

यह system online system का **बिल्कुल exact copy** है। Online जैसा ही interface, same functionality, same department structure।

## 🔗 **Online vs Offline Comparison**

### **Online System:**
- URL: https://replit.com/...
- Database: PostgreSQL (Cloud)
- Multiple users simultaneously

### **Offline System (This Package):**
- URL: http://localhost:5000
- Database: SQLite (Local file)
- Single user at a time
- **EXACT SAME INTERFACE & FUNCTIONALITY**

## 🚀 **Quick Start**

### **Method 1: Simple Start**
```bash
# Double-click this file:
run_system.bat
```

### **Method 2: Manual Start**
```bash
# Install packages first
pip install -r requirements.txt

# Run the system
python app.py
```

## 🔐 **Login Credentials**

### **Organizational Access:**
- **Admin:** admin / admin123
- **SCSHS:** scshs / scshs123
- **SCSSV:** scssv / scssv123  
- **JBS:** jbs / jbs123
- **SANTHA:** santha / santha123
- **MES:** mes / mes123

### **Fee Management Access:**
- **Admin:** admin / admin123
- **Table1:** table1 / table1123
- **Table2:** table2 / table2123
- **Table3:** table3 / table3123

## 📊 **Complete Features**

### **✅ Organization Management**
- Department-wise dashboard
- User authentication & role management
- Announcements & events
- Multi-department coordination

### **✅ Fee Management System**
- Student fee collection
- Receipt generation
- Payment tracking
- Multiple payment modes
- Comprehensive reporting

### **✅ Student Management**
- Student database
- Excel import/export
- Academic records
- Marks entry system
- SMS sheet generation

### **✅ Stock Management**
- Department-wise stock records
- Excel upload capability
- Inventory tracking
- Stock reports

### **✅ Demand & Purchase Management**
- Demand request system
- Purchase order management
- Supplier management
- Department-wise filtering
- SANTHA centralized control

### **✅ Academic Management**
- Marks entry for multiple exams
- Grade calculation
- Performance analytics
- Report card generation
- Class-wise statistics

## 🔧 **Technical Details**

### **Database:**
- **Type:** SQLite (local file)
- **Location:** `instance/exact_online_copy.db`
- **Auto-created:** Yes, on first run

### **File Structure:**
```
├── app.py              # Main application (exact copy)
├── models.py           # Database models
├── templates/          # HTML templates (copied from online)
├── static/             # CSS, JS, assets (copied from online)
├── instance/           # Database & settings
├── uploads/            # File uploads
├── requirements.txt    # Python packages
└── run_system.bat      # Windows launcher
```

### **Dependencies:**
- Flask 3.0.3
- SQLAlchemy 2.0.34
- Pandas 2.2.2
- OpenPyXL 3.1.5
- Other packages as per online system

## 🎨 **User Interface**

### **Home Page:**
- **Same design** as online system
- **Same department cards** with colors
- **Same navigation** structure
- **Same tricolor theme**

### **Department Pages:**
- **Identical layout** to online
- **Same tabs:** लेखा, शिक्षण, प्रशासन, स्टॉक
- **Same functionality** in each tab
- **Same access controls**

### **Fee Management:**
- **Same dashboard** as online
- **Same forms** and interfaces
- **Same report formats**
- **Same receipt design**

## 📱 **Mobile Responsive**

- **Same responsive design** as online
- **Same mobile navigation**
- **Same tablet view**
- **Same desktop layout**

## 🔄 **Data Migration**

### **From Online to Offline:**
1. Export data from online system
2. Import to offline SQLite database
3. All data preserved exactly

### **From Offline to Online:**
1. Export SQLite data
2. Import to online PostgreSQL
3. Seamless transition

## 🛠️ **Troubleshooting**

### **Common Issues:**

**1. Python not found:**
```
Install Python 3.8+ from python.org
Check "Add Python to PATH" during install
```

**2. Packages not installing:**
```
pip install -r requirements.txt
```

**3. Database errors:**
```
Delete instance/ folder and restart
System will recreate database
```

**4. Port 5000 busy:**
```
Change port in app.py:
app.run(host='127.0.0.1', port=5001)
```

## 🏆 **Success Indicators**

### **System Working When:**
- ✅ Browser opens to http://localhost:5000
- ✅ Home page shows department cards
- ✅ Login works with demo credentials
- ✅ Department dashboards load correctly
- ✅ Fee management system accessible
- ✅ Student data can be managed
- ✅ Excel upload/download works
- ✅ All tabs and features functional

## 📞 **Support**

### **If System Not Working:**
1. Check Python installation
2. Run: `pip install -r requirements.txt`
3. Restart computer if needed
4. Check antivirus settings
5. Try running as administrator

### **System Requirements:**
- **OS:** Windows 10/11
- **Python:** 3.8+
- **RAM:** 2GB minimum
- **Storage:** 100MB free space
- **Internet:** Required for package installation only

## 🎯 **Final Notes**

**यह system बिल्कुल online system के जैसा है:**
- Same interface
- Same colors
- Same functionality  
- Same data structure
- Same user experience

**Only difference: Database location (SQLite vs PostgreSQL)**

**Perfect for:** PC users who want exact online functionality offline!