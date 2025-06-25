# संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम
## Fee Management System Setup Instructions

### आवश्यक सॉफ्टवेअर (Required Software):
1. **Python 3.8 या त्यापेक्षा जास्त** - https://python.org वरून download करा
2. **ब्राउझर** - Chrome, Firefox, Edge कोणतेही

### सेटअप करण्याचे Steps:

#### पहिला Method - Automatic Setup (शिफारस केलेली):
1. `fee_management_system_complete.tar.gz` file extract करा
2. फोल्डरमध्ये जा आणि `run.bat` file वर double-click करा
3. Command window उघडेल आणि automatic सर्व packages install होतील
4. Browser मध्ये जा: `http://localhost:5000`

#### दुसरा Method - Manual Setup:
1. File extract करा
2. Command Prompt उघडा आणि folder मध्ये जा
3. हे commands चालवा:
   ```
   pip install flask flask-sqlalchemy flask-login werkzeug openpyxl pandas xlsxwriter
   python main.py
   ```
4. Browser मध्ये जा: `http://localhost:5000`

### Default Login Details:
- **Admin Login:**
  - Username: `admin`
  - Password: `admin123`

- **Counter Login:**
  - Table1 - Username: `table1`, Password: `table123`
  - Table2 - Username: `table2`, Password: `table123`
  - Table3 - Username: `table3`, Password: `table123`

### Features:
- ✅ Student Management (विद्यार्थी व्यवस्थापन)
- ✅ Fee Collection (फी संकलन)
- ✅ Receipt Generation (पावती निर्मिती)
- ✅ Reports (अहवाल)
- ✅ Excel Import/Export
- ✅ SMS Notifications
- ✅ Multi-user Support

### समस्या निराकरण (Troubleshooting):
1. **Python नाही मिळत**: Python website वरून install करा आणि "Add to PATH" option select करा
2. **Module Error**: `run.bat` file वापरा जी automatic packages install करेल
3. **Port Error**: दुसरे software port 5000 वापरत असेल तर बंद करा

### संपर्क:
तांत्रिक समस्यांसाठी system administrator शी संपर्क साधा.