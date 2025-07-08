# Standalone Fee Management System

## Overview
यह एक स्वतंत्र Fee Management System है जो separately deploy करके organizational website से link किया जा सकता है।

## Features
- ✅ **User Authentication** - Multi-user login system (Admin, Table1, Table2, Table3)
- ✅ **Student Management** - Complete student data management
- ✅ **Fee Collection** - Fee collection with receipt generation
- ✅ **Reports** - Comprehensive fee collection reports
- ✅ **Dashboard** - Real-time statistics and quick actions

## Installation & Deployment

### 1. Create New Replit App
1. Replit पर जाकर "Create App" पर click करें
2. "Import from GitHub" या "Blank Repl" select करें
3. Python environment choose करें

### 2. Setup Files
निम्नलिखित files copy करें:
- `standalone_fee_app.py` (main application file)
- `templates/fee_login.html`
- `templates/fee_dashboard.html`
- `templates/fee_students.html`
- `templates/fee_collection.html`
- `templates/fee_reports.html`

### 3. Dependencies
आपके Replit app में ये packages install करें:
```
flask
flask-sqlalchemy
flask-login
werkzeug
```

### 4. Run Configuration
Main file को `standalone_fee_app.py` set करें या `main.py` में import करें:
```python
from standalone_fee_app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
```

### 5. Database Setup
Application automatically create करेगा:
- SQLite database (local development)
- PostgreSQL (production - if DATABASE_URL provided)
- Default users और sample data

## Default Login Credentials

| User | Username | Password | Role |
|------|----------|----------|------|
| Admin | admin | admin123 | Administrator |
| Table1 | table1 | table123 | Fee Collector |
| Table2 | table2 | table123 | Fee Collector |
| Table3 | table3 | table123 | Fee Collector |

## Integration with Organizational Website

### Method 1: External Link
आपकी organizational website में:
```html
<a href="https://your-fee-app.replit.dev" target="_blank">
    Fee Management System
</a>
```

### Method 2: iFrame (Optional)
```html
<iframe src="https://your-fee-app.replit.dev" 
        width="100%" height="600px" frameborder="0">
</iframe>
```

## Features Details

### 1. Dashboard
- Real-time statistics
- Recent receipts
- Quick action buttons
- User-specific information

### 2. Student Management
- Add/Edit/Delete students
- Search functionality
- Class and division organization
- Admission number tracking

### 3. Fee Collection
- Select student from dropdown
- Multiple payment modes
- Automatic receipt generation
- Fee type selection

### 4. Reports
- All receipts listing
- Date-wise filtering
- Payment mode filtering
- Excel export capability

## Customization

### School Information
`standalone_fee_app.py` में school details update करें:
```python
# School settings
SCHOOL_NAME = "आपका स्कूल नाम"
SCHOOL_ADDRESS = "आपका पता"
# etc.
```

### Fee Types
Default fee types modify करें या database से add करें:
```python
fee_types_data = [
    {'name': 'शाळा फी', 'amount': 1000.0},
    {'name': 'परीक्षा फी', 'amount': 200.0},
    # Add more...
]
```

## Production Deployment

### Environment Variables
```
SESSION_SECRET=your_secret_key_here
DATABASE_URL=postgresql://... (optional)
```

### Replit Deployment
1. App को test करें
2. "Deploy" button पर click करें
3. Public URL copy करें
4. Organizational website में link add करें

## Support
यदि कोई समस्या आए तो:
1. Console logs check करें
2. Database connection verify करें
3. Dependencies properly installed हैं या नहीं check करें

## Benefits of Standalone Approach
- ✅ **Independent Maintenance** - Each system separately updateable
- ✅ **No Code Mixing** - Clean separation of concerns
- ✅ **Scalable** - Easy to add more systems
- ✅ **Professional** - Industry-standard microservices approach
- ✅ **Reliable** - If one system fails, others continue working