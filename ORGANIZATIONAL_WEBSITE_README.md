# संस्कृती संवर्धन मंडळ - Organizational Website

## Project Overview
Complete organizational management system for संस्कृती संवर्धन मंडळ with 5 departments:
- श्री छत्रपति शिवाजी हायस्कूल (SCSHS)
- श्री छत्रपति शाहू सैनिक विद्यालय (SCSSV)  
- श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल (JBS)
- संस्कृती संवर्धन मंडळ - संथा (SANTHA)
- प्रशासन विभाग (ADMIN)

## Features Implemented

### 1. Homepage with 3D Department Tabs
- Beautiful gradient background with tricolor theme
- Interactive 3D department tabs with hover effects
- Responsive design for all devices

### 2. Smart Login System
- Dynamic credentials display based on selected department
- Auto-fill login forms
- Department-specific authentication

### 3. Department Dashboard with 5 Sub-tabs
Each department has organized sub-sections:
- **लेखा विभाग** - Financial management and fee collection
- **शिक्षण विभाग** - Education management and student records
- **शाळा प्रशासन** - Administrative functions and announcements
- **स्टॉक रेकॉर्ड** - Inventory management and stock tracking
- **एडमिन** - Department information editing and system settings

### 4. Department Information Management
- Complete CRUD operations for department details
- Real-time updates across all pages
- Editable fields: Name, Description, Contact, Address, etc.

### 5. User Authentication & Role Management
- Multi-level user access control
- Department-specific user permissions
- Secure password hashing

## Installation Instructions

### 1. Extract Files
```bash
tar -xzf OrganizationalWebsite_Complete_YYYYMMDD.tar.gz
```

### 2. Install Dependencies
```bash
pip install flask flask-sqlalchemy flask-login psycopg2-binary gunicorn
```

### 3. Database Setup
- Configure PostgreSQL database
- Set DATABASE_URL environment variable
- Run the application to auto-create tables

### 4. Run Application
```bash
# Development
python organization_app.py

# Production
gunicorn --bind 0.0.0.0:5000 organization_app:app
```

## Login Credentials

### Department Access:
- **हायस्कूल**: scshs_admin / password123
- **सैनिक विद्यालय**: scssv_admin / password123  
- **जुनियर स्कूल**: jbs_admin / password123
- **संथा विभाग**: santha_admin / password123
- **प्रशासन**: admin / admin123

## Technical Architecture

### Backend:
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: PostgreSQL with department-wise data isolation
- **Authentication**: Flask-Login with role-based access
- **API**: RESTful endpoints for real-time updates

### Frontend:
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari)
- **Design**: Indian tricolor theme with 3D effects

### Key Files:
- `organization_app.py` - Main application file
- `templates/organization_*.html` - All HTML templates
- `models.py` - Database models
- `config.py` - Configuration settings

## Database Models

### OrganizationUser
- Multi-department user management
- Role-based permissions (admin, coordinator, user)
- Department-specific access control

### Department
- Complete organizational information
- Editable department details
- Hierarchical structure support

### Announcement & Event
- Department-specific announcements
- Event management with scheduling
- Priority-based notifications

## Features Summary

✓ **Multi-Department Management** - 5 independent departments
✓ **3D Interactive Interface** - Modern, engaging design
✓ **Smart Authentication** - Auto-fill login with department detection
✓ **Real-time Editing** - Live department information updates
✓ **Responsive Design** - Works on all devices
✓ **Marathi Support** - Complete localization
✓ **Role-based Access** - Secure permission system
✓ **Sub-tab Organization** - 5 functional areas per department

## Deployment Options

### Local Development:
- SQLite database for testing
- Debug mode enabled
- Hot reload functionality

### Production Deployment:
- PostgreSQL database
- Gunicorn WSGI server
- Environment-based configuration
- Scalable architecture

## Support & Maintenance

This system is designed for:
- Educational institutions
- Multi-department organizations
- Administrative management
- User role segregation

## Version Information
- Created: July 8, 2025
- Technology: Flask + PostgreSQL
- Design: Bootstrap 5 + Custom CSS
- Language Support: Marathi + English

---

**संस्कृती संवर्धन मंडळ** - शिक्षण, संस्कृती आणि समाजसेवा