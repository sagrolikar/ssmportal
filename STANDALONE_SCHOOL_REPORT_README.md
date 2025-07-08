# Standalone School Report Management System

## Overview
हे एक स्वतंत्र School Report Management System आहे जो separately deploy करके organizational website से link किया जा सकता है।

## Features
- ✅ **Multi-User Authentication** - Admin, Principal, Teachers with role-based access
- ✅ **Student Management** - Complete student database with academic information
- ✅ **Subject Management** - Subject creation and organization by class
- ✅ **Exam Management** - Create and manage different types of exams
- ✅ **Result Entry** - Enter marks and generate grades automatically
- ✅ **Analytics Dashboard** - Performance analytics and reports
- ✅ **Individual Reports** - Detailed student-wise performance reports

## Installation & Deployment

### 1. Create New Replit App for School Reports
1. Replit पर जाकर "Create App" पर click करें
2. "Python" environment choose करें
3. App name: "School-Report-System" या similar

### 2. Setup Files
निम्नलिखित files copy करें:
- `standalone_school_report_app.py` (main application file)
- `templates/report_*.html` (all report templates)

### 3. Dependencies
आपके Replit app में ये packages install करें:
```
flask
flask-sqlalchemy
flask-login
werkzeug
```

### 4. Run Configuration
Main file को `standalone_school_report_app.py` set करें या `main.py` में import करें:
```python
from standalone_school_report_app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)
```

### 5. Database Setup
Application automatically create करेगा:
- SQLite database (local development)
- PostgreSQL (production - if DATABASE_URL provided)
- Default users, subjects, students और sample data

## Default Login Credentials

| User | Username | Password | Role | Access |
|------|----------|----------|------|--------|
| Admin | admin | admin123 | Administrator | Full System Access |
| Principal | principal | principal123 | Principal | Reports & Analytics |
| Teacher 1 | teacher1 | teacher123 | Teacher | मराठी Subject |
| Teacher 2 | teacher2 | teacher123 | Teacher | गणित Subject |

## System Features

### 1. Dashboard
- Real-time statistics (students, subjects, exams, results)
- Recent results display
- Quick action buttons
- Role-specific information

### 2. Student Management
- Add/Edit/Delete students
- Academic information tracking
- Parent contact details
- Class and division organization

### 3. Subject Management
- Create subjects by class
- Set maximum marks
- Subject code assignment
- Teacher assignment

### 4. Exam Management
- Create different exam types (Unit Test, Half Yearly, Annual)
- Schedule exams by date
- Class-wise exam organization
- Exam history tracking

### 5. Result Entry
- Enter marks for students
- Automatic grade calculation
- Remarks and comments
- Teacher-wise result tracking

### 6. Analytics & Reports
- Class-wise performance analysis
- Subject-wise performance trends
- Individual student reports
- Performance comparison charts

## Integration with Organizational Website

### Method 1: External Link (Recommended)
आपकी organizational website में:
```html
<!-- In शिक्षण विभाग section -->
<a href="https://your-school-reports.replit.dev" target="_blank" class="btn btn-success">
    <i class="fas fa-chart-line"></i> Student Report System उघडा
</a>
```

### Method 2: iFrame Integration
```html
<div class="modal fade" id="reportSystemModal" tabindex="-1">
  <div class="modal-dialog modal-xl">
    <div class="modal-content">
      <div class="modal-body p-0">
        <iframe src="https://your-school-reports.replit.dev" 
                width="100%" height="600px" frameborder="0">
        </iframe>
      </div>
    </div>
  </div>
</div>
```

## Customization

### School Information
`standalone_school_report_app.py` में school details update करें:
```python
# School settings
SCHOOL_NAME = "आपला स्कूल नाव"
ACADEMIC_YEAR = "2024-25"
# etc.
```

### Grading System
Grade calculation logic modify करें:
```python
def calculate_grade(percentage):
    if percentage >= 90: return 'A+'
    elif percentage >= 80: return 'A'
    elif percentage >= 70: return 'B+'
    # etc.
```

### Subjects and Classes
Default subjects and classes modify करें database setup में।

## API Integration (Optional)

### Get Student Results
```python
@app.route('/api/student/<int:student_id>/results')
def get_student_results(student_id):
    # Return JSON data for integration
```

### Export Reports
```python
@app.route('/api/export/class/<class_name>')
def export_class_report(class_name):
    # Generate Excel/PDF reports
```

## Production Deployment

### Environment Variables
```
SESSION_SECRET=your_secret_key_here
DATABASE_URL=postgresql://... (optional)
SCHOOL_NAME=Your School Name
ACADEMIC_YEAR=2024-25
```

### Replit Deployment Steps
1. All files को properly upload करें
2. Dependencies install करें
3. App को test करें (login, basic functionality)
4. "Deploy" button पर click करें
5. Public URL copy करें
6. Organizational website में link add करें

## Benefits of This System

### For Schools
- ✅ **Paperless Records** - Digital result management
- ✅ **Instant Analytics** - Real-time performance insights
- ✅ **Parent Communication** - Easy report sharing
- ✅ **Teacher Efficiency** - Quick result entry and analysis

### For Integration
- ✅ **Independent System** - No dependency on main website
- ✅ **Professional Interface** - Clean and user-friendly
- ✅ **Scalable** - Can handle multiple classes and subjects
- ✅ **Secure** - Role-based access control

## Troubleshooting

### Common Issues
1. **Login Problems**: Check default credentials
2. **Database Issues**: Ensure SQLAlchemy setup is correct
3. **Permission Errors**: Verify user roles and access rights
4. **Performance Issues**: Check database indexing for large datasets

### Support
यदि कोई समस्या आए तो:
1. Console logs में errors check करें
2. Database connection verify करें
3. User permissions check करें
4. Sample data properly loaded है या नहीं verify करें

यह system completely standalone है और आसानी से deploy किया जा सकता है!