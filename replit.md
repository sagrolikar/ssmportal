# Fee Management System - Replit Documentation

## Overview

This is a comprehensive multi-organization management system for संस्कृती संवर्धन मंडळ (Cultural Development Association), supporting 5 educational institutions: SCSHS, SCSSV, JBS, MES, and KVK. The system is built using Flask (Python web framework) with multi-tenant architecture providing organization-specific functionality for student management, fee collection, receipt generation, reporting, and administrative operations.

## System Architecture

### Backend Architecture
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (with PostgreSQL support configured via Drizzle ORM)
- **Authentication**: Flask-Login for session management
- **File Processing**: openpyxl and pandas for Excel operations
- **PDF Generation**: WeasyPrint for receipt printing
- **SMS Integration**: Twilio for receipt notifications

### Frontend Architecture
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808)

### Key Components

1. **Multi-Organization Management**
   - 5 institutions under संस्कृती संवर्धन मंडळ umbrella
   - Organization selector interface (/multi-org)
   - Multi-tenant database with organization-specific data segregation
   - Cross-organization reporting and consolidated dashboards

2. **Student Management (Organization-wise)**
   - Student registration and data management per organization
   - Excel import/export functionality
   - Class and division organization per institution
   - Student transfer capabilities between organizations

3. **Fee Collection System (Organization-specific)**
   - Multiple fee types (Regular fees, Package fees) per organization
   - Organization-wise payment tracking with receipt generation
   - Separate receipt numbering per organization (NIY/PKG series)
   - Multiple payment modes (Cash, Online, Bank Transfer)

4. **Receipt Management (Per Organization)**
   - Dual receipt printing (side-by-side format) with organization branding
   - A4 optimized layouts with organization-specific headers
   - Receipt reprint functionality accessible to all user types
   - Receipt deletion functionality (Admin only)
   - Organization-wise receipt search and management

5. **Reporting Module (Multi-Organization)**
   - Organization-specific reports (monthly, class-wise, fee type analysis)
   - Consolidated reports across all organizations
   - Comparative analysis between organizations
   - Excel export functionality with organization filters

6. **Department Management**
   - लेखा विभाग (Accounts Department): Fee management, financial reports, receipt operations
   - प्रशासन विभाग (Administration Department): Student management, staff management, academic records
   - Role-based access control per organization and department

7. **Settings Management (Organization-aware)**
   - Organization information configuration
   - Fee type management per organization
   - User account management with organization assignments
   - Multi-organization backup and restore functionality

## Data Flow

1. **Student Data Entry**: Students can be added manually or via Excel upload
2. **Fee Configuration**: Admin sets up fee types and amounts
3. **Fee Collection**: Counter users collect fees and generate receipts
4. **Report Generation**: System generates various reports based on collected data
5. **Receipt Printing**: Dual receipts are generated for record keeping

## External Dependencies

### Python Packages
- Flask 3.0.3 (Web framework)
- Flask-SQLAlchemy 3.1.1 (Database ORM)
- Flask-Login 0.6.3 (Authentication)
- openpyxl 3.1.5 (Excel processing)
- pandas 2.2.2 (Data manipulation)
- WeasyPrint 62.3 (PDF generation)
- Twilio 9.2.4 (SMS notifications)
- Gunicorn 23.0.0 (Production server)

### Frontend Libraries
- Bootstrap 5.3.0 (UI framework)
- Font Awesome 6.0 (Icons)
- Google Fonts (Typography)

### Database Integration
- SQLite (default development database)
- PostgreSQL support configured for production
- Drizzle ORM compatibility layer

## Deployment Strategy

### Development Environment
- Local development using `python main.py`
- SQLite database stored in `instance/` directory
- Debug mode enabled for development

### Production Environment
- Gunicorn WSGI server
- PostgreSQL database
- Autoscale deployment target
- Port 5000 mapped to external port 80

### File Structure
```
/
├── app.py (Main Flask application)
├── main.py (Application entry point)
├── models.py (Database models)
├── config.py (Configuration management)
├── templates/ (HTML templates)
├── static/ (CSS, JS, uploads)
├── instance/ (SQLite database, settings)
└── various setup scripts (.bat files)
```

### Multi-user Support
- Admin users (full system access)
- Counter users (Table1, Table2, Table3 for fee collection)
- Role-based access control

### Key Features
- Marathi language support throughout the interface
- Side-by-side receipt printing for official records
- Excel import/export with flexible column mapping
- SMS notifications for receipt confirmations
- Comprehensive reporting with Excel export
- School branding customization

## User Preferences

Preferred communication style: Simple, everyday language.

## Changelog

Changelog:
- June 13, 2025. Initial setup
- June 15, 2025. Added online payment serial numbering feature - separate "ऑनलाइन पेमेंट क्र." column with 0001, 0002 format for bank statement reconciliation
- June 15, 2025. Enhanced online payments report with individual fee type columns, filtered zero amounts, and proper Excel export format for bank reconciliation
- June 16, 2025. Added user login tracking to all reports - "संकलनकर्ता" column shows which user (Table1/Table2/Table3/Admin) collected each fee
- June 16, 2025. Added UTR NO column to नियमित फी and पॅकेज फी reports for online payment reference tracking
- June 17, 2025. Completed dashboard table-wise collection display feature - shows today's fee collections breakdown by each table login (Table1/Table2/Table3/Admin) with separate cash and online amounts in clean tabular format. Removed unnecessary total collection boxes as per user feedback. All authentication issues resolved with immediate JavaScript data loading.
- June 24, 2025. Implemented Settings tab access restriction - only Admin login can see and access Settings tab in navigation menu. Table1/Table2/Table3 users no longer have Settings access for security.
- June 25, 2025. Migrated system from local SQLite to cloud PostgreSQL database. Users and fee types successfully migrated. Application now runs entirely online with persistent cloud storage. Student data migration in progress - system operational with cloud database.
- June 25, 2025. Added comprehensive backup/restore functionality in Admin Settings. Users can now download complete database backups (JSON format) and restore data from backup files. Supports offline-to-online and online-to-offline data migration. Includes safety confirmations and detailed status feedback.
- June 25, 2025. Enhanced backup system with dual formats: JSON backups for simple data transfer and Instance folder backups for complete offline applications. Instance backups create SQLite databases with full data migration, perfect for portable applications and Google Drive storage.
- June 25, 2025. Created FeeManagementSystem_GoogleDrive_Ready.zip (181 KB) - Windows-ready package with Chrome icon compatibility, auto-browser launch via start_browser.bat, and complete setup instructions for Google Drive users. Fixed main.py for proper startup sequence and browser integration.
- June 25, 2025. Created FeeManagementSystem_NoServer.zip (182 KB) - Completely standalone system with no Replit server dependency. Uses SQLite database, runs locally, works offline after setup, Google Drive compatible. Perfect solution for avoiding server downtime issues.
- June 25, 2025. Fixed localhost connection issues and created FeeManagementSystem_Fixed_Standalone.zip (154 KB) - Resolved Flask configuration problems, improved browser auto-launch, enhanced error handling, and simplified requirements for better local server startup.
- July 8, 2025. Implemented comprehensive multi-organization management system for संस्कृती संवर्धन मंडळ covering 5 institutions: SCSHS (श्री छत्रपती शिवाजी हायस्कूल), SCSSV (श्री शाहू सैनिकी विद्यालय), JBS (श्री छत्रपती जूनियर बेसिक स्कूल), MES (मिलेनियम स्कूल), and KVK (कृषी विद्यान केंद्र). Added multi-tenant database architecture with organization-specific data segregation, organization selector interface at /multi-org, and department-wise access modules for लेखा विभाग (Accounts) and प्रशासन विभाग (Administration). System now supports organization-wise fee management, separate receipt numbering per organization, and cross-organization reporting capabilities. User confirmed SCSHS selection working with full functionality.
- July 8, 2025. Completed final multi-organization interface optimization: Simplified to लेखा विभाग only as per user request, removed login requirement for /multi-org route, implemented homepage redirect to organization selector, added auto-open functionality that launches Fee Collection in new tab after organization selection. System fully operational - user successfully selected SCSHS organization and fee collection app launched perfectly. All 5 organizations (SCSHS, SCSSV, JBS, MES, KVK) available and functional.