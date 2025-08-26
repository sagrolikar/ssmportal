## Overview
This project is a comprehensive fee management system for educational institutions, specifically designed for संस्कृति संवर्धन मंडळ (Cultural Development Association). Its primary purpose is to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. Key capabilities include support for multiple fee types and payment modes, localized features like dual receipt printing and Marathi language support. The business vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
CRITICAL: Purchase logout should NOT redirect to main page - user preference "nahi logout kelyavar mukhypage var jat ahe , tyachi garja nahi mukhypage sathi apan alredy button thevle ahe" (no need to go to main page after logout, we already have button for main page). System should stay in SANTHA dashboard and activate Admin tab.
CRITICAL: Department Isolation - user preference "kuthlyahi vibhagat kahi changes kele ki itar vibhgatil cantent kiva settingla dhakka lagu naye" (changes made to any department should not affect content or settings of other departments). Maintain strict department segregation and avoid cross-department impact when implementing fixes.
CRITICAL: All student content, uploaded data, marks, and user information must remain completely safe during any future updates or changes. NO DATA DELETION allowed without explicit user permission. Backup procedures mandatory before any system modifications.

## System Architecture

### Backend
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production)
- **Authentication**: Flask-Login for session management, with departmental login forms and password authentication.
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting, Settings, Demand & Purchase, Stock, Alumni, Teacher, Meeting, Social Media.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, multi-departmental support, and dynamic department activation/deactivation.
- **Design Patterns**: Separation of Concerns, with organizational website, fee system, and student report system integrated.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing (every 2 hours), comprehensive coverage (database, files, configurations), and ZIP archival.

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808), complemented by specific departmental themes (e.g., Space theme for Vedayan Science Center).
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, professional visual styling with gradients and organized tabs. UI stability and preservation of tab states are prioritized. Business card authentication systems, compact admin login boxes, and live date-time display with Marathi format are integrated. Header includes logo, title, and notification button.
- **Key Functionality**: Direct links to "आहवाल केंद्र" and "गुण नोंदणी" on the main dashboard. Bulk student deletion with checkboxes and tab-specific isolation. Comprehensive bulk and selective PDF download functionality with progress tracking. Streamlined UI by removing unnecessary month selection dropdowns. Accurate unit test marks display and clear functionality with data isolation.

## External Dependencies

### Python Packages
- Flask
- Flask-SQLAlchemy
- Flask-Login
- openpyxl
- pandas
- WeasyPrint
- Twilio
- Gunicorn
- qrcode

### Frontend Libraries
- Bootstrap 5.3.0
- Font Awesome 6.0
- Google Fonts

### Database Integration
- SQLite
- PostgreSQL

### APIs/Services
- Twilio (for SMS notifications)
- Google Fonts (for typography)
- Custom internal APIs for data submission and retrieval (e.g., for coordination, timetable, social media, recent changes, marks, and auto-backup status).
- External Student Report System (integrated via internal routing)

### Domain Configuration
- Primary access via: `https://ssmportal.net`
- Backup URL: `https://sanskruti-educational-system-martandmayank12.replit.app`

## Recent Changes
- Added 9 navigation tabs to school reports dashboard with proper gradient styling and FontAwesome icons
- Fixed template file confusion - corrected implementation to use report_dashboard.html
- Enhanced database integration to prioritize loading student data from database for all classes
- Resolved hardcoded class display issue - now dynamically displays correct class names
- Preserved original teacher-uploaded order and roll numbers exactly as provided in Excel sheets - no automatic sorting or roll number modifications to maintain consistency with teacher's attendance registers
- **CRITICAL FIX**: Excel upload session management - Teachers now stay logged in after uploading Excel files, no more forced logout
- **SUCCESS NOTIFICATIONS**: Added comprehensive flash message system to report_students.html template for clear Excel upload success feedback
- **IMPROVED WORKFLOW**: Excel upload now redirects directly to student management page with success message instead of preview page
- **DATABASE BACKUP**: Enhanced automatic backup system saves all uploaded student data permanently to PostgreSQL database (52 students saved for srinivas-6th C, 65 students for ashok-10th C)
- **SESSION PRESERVATION**: Fixed redirect flow to maintain teacher login sessions and display proper success notifications like "✅ Excel Sheet Successfully Uploaded! X विद्यार्थी यशस्वीरित्या upload झाले आहेत"
- **AUGUST 25, 2025 - MAJOR STABILITY FIXES**:
  - **UnboundLocalError Fix**: Resolved teacher_files variable initialization error that caused Internal Server Error on reports page
  - **Data Consistency**: Eliminated confusing demo/fallback data sources that caused inconsistent student display (sometimes showing wrong students like "Siddharth Bagate" instead of actual uploaded students)
  - **Cleaned Data Sources**: Removed problematic marks files containing incorrect student names, ensuring database-first approach works consistently
  - **100% Database Priority**: System now exclusively loads students from PostgreSQL database, eliminating random demo data appearances
  - **Stable Reports**: 6th C now consistently shows 52 actual uploaded students, 5th C shows 51 students - no more confusion between real and demo data
  - **COMPREHENSIVE SYSTEM VERIFICATION**: Verified all 29 classes (5th A to 10th E) are clean with no confusing demo data issues. Every class displays only actual uploaded students with database-first approach working correctly across entire system.
- **AUGUST 26, 2025 - UPLOAD SYSTEM & MARKS ENTRY ENHANCEMENTS**:
  - **SMART UPLOAD LOGIC**: Implemented intelligent "DELETE + CREATE" upload process that automatically preserves existing marks when teachers re-upload student data
  - **MARKS PRESERVATION**: System now detects if marks have been entered and preserves them during Excel re-uploads, preventing data loss
  - **ABSENT STUDENT SUPPORT**: Added comprehensive "A" input support for absent students across all exam types (घटक चाचणी, प्रथम सत्र परीक्षा, द्वितीय सत्र परीक्षा)
  - **ENHANCED VALIDATION**: Added marks range validation (0-100 for main exams, 0-20 for unit tests) with proper error messages
  - **ALL CLASSES SECURED**: Fixed remaining 3 classes (6th B, 6th D, 7th B) to have permanent database storage - all 29 classes now fully secure
  - **DEPLOYMENT READY**: Complete system ready for production deployment with all data safely stored in permanent PostgreSQL database