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

🔒 TEACHER LOGIN EXCEL EXPORT MISSING CLASSES FIXED: "ok save kara" - Resolved critical issue where SCSHS प्रशासन tab teacher login Excel export was missing several classes (7A, 7B, 7D, 8D, 9A-9E). Added 9 missing teacher entries to teacher_logins database table with standard format (श्री शिक्षक + class designation), username pattern (teacher7a, teacher8d, teacher9a-9e), and default password (scshs123). Database now contains complete coverage: 5th A-D, 6th A-D, 7th A-D, 8th A-F, 9th A-F, 10th A-E for total of 29 teachers. Excel export functionality now includes all classes without requiring re-download after password changes. User can edit teacher names and passwords through admin interface while maintaining complete class coverage in exports.

🔒 DEPARTMENT DATA ISOLATION SECURITY IMPLEMENTED: "pratek school cha data sepret database asla pahije ekmekachnche crossing hou naye kalji ghya" - Implemented comprehensive multi-layer security to ensure complete data separation between schools/departments. Database-level constraints prevent empty/invalid departments, application-level validation blocks unauthorized access, and API-level security ensures strict department filtering. Fixed duplicate API routes causing cross-department contamination. Each school now has completely isolated data: JBS(3 teachers), MES(2), SCSHS(20), SCSSV(2), TCS(2), BBA(3). Session key synchronization resolved. Cross-contamination prevention active with department whitelist validation. Complete department isolation achieved with multiple security layers preventing any data crossing between schools.

🔒 TEACHER EDIT MODAL SYSTEM FIXED: "ok jhale save kara sarv" - Fixed critical teacher edit modal functionality across all departments. SCSHS database cleanup completed - removed 19 demo/temp teachers, maintaining only 20 real teachers for clean organization. Enhanced API security with referrer-based department detection to prevent cross-department teacher access. Fixed JavaScript field mapping issue (teacher.classes → teacher.class) that was causing "undefined" values in teacher edit modals. Added BBA college to department whitelist with 3 demo teachers (संजय कुलकर्णी-FY BBA, रविंद्र पाटील-SY BBA, सुनिता देशमुख-TY BBA). All departments now have functional teacher edit capabilities with proper department isolation. Updated database constraints to include BBA in valid department list. Teacher data integrity maintained across all 6 departments: SCSHS(20), JBS(3), MES(2), SCSSV(2), TCS(2), BBA(3).

🔒 ALL CLASS ROOM DATA COMPLETION DASHBOARD IMPLEMENTED: "eka kam kara prashasan madhe" - Successfully created comprehensive "All Class Room" tab in प्रशासन section with real-time data completion tracking. Features include: color-coded progress dashboard with green/red badges, complete coverage of all 29 SCSHS classes (5th A-D through 10th A-E), automatic detection of student data in temp_uploads directory, ghatak/first term/second term marks analysis from student_marks directory, percentage completion bars with dynamic color coding, summary statistics with visual indicators. System correctly identifies: 8 classes with student data uploaded (5th A:58 students, 6th A-D:52+ students, 10th C:73 students), 1 class with complete marks data (5th A), missing data for 7th, 8th, 9th classes requiring teacher uploads. API endpoints /api/check-class-student-data and /api/check-class-marks-data provide backend data analysis. Dashboard shows real completion status helping identify data gaps for administrative planning.

🔒 PRODUCTION DATA SAFETY CRITICAL: "student cha cantent saf rahila pahije karan site att working suru jhale user kadun" - System now in PRODUCTION USE with active users. CRITICAL REQUIREMENT: All student content, uploaded data, marks, and user information must remain completely safe during any future updates or changes. Data persistence guaranteed for: temp_uploads/ student files, student_marks/ marks files, teacher login database, all uploaded Excel data, user sessions and preferences. Future development must follow strict data preservation protocols. NO DATA DELETION allowed without explicit user permission. Backup procedures mandatory before any system modifications.

🔒 DATABASE BACKUP SOLUTION IMPLEMENTED AND TESTED: "ok data jat nahi ok ahe save kara sarv" - PRODUCTION DATA LOSS ISSUE PERMANENTLY RESOLVED! ROOT CAUSE: Only hardcoded files (shital_5th, ashok_10th, sairam_6th) were preserved, other teacher uploads deleted during deployments. SOLUTION: Created StudentData database model for permanent storage with PostgreSQL backend. TECHNICAL IMPLEMENTATION: Dual storage system (file + database), automatic backup during upload_students() function, database-first reading with file fallback, updated API endpoints for real-time tracking. All teacher uploads now permanently stored in PostgreSQL database preventing any data loss during deployments. System priorities: Database → Cache → Files. Data persistence guaranteed for all teachers including sarika, suman, sunita uploads. PRODUCTION TESTED AND CONFIRMED: User verified data safety after deployment. Production deployment safe - no more student data loss! Database backup system fully operational and protecting all teacher-uploaded student content.

🔒 SCSHS STUDENT COUNT ACCURACY FIXED: "cokunt chukiche ahet 5A madhe 58 student data ahe" - Resolved hardcoded student count issue where all classes displayed 25 students instead of actual uploaded data count. Implemented dynamic student counting from temp_uploads JSON files with proper format handling for "5 A", "5th A", "5A" etc. Enhanced both teacher login access and URL parameter access paths with real-time data parsing. System now correctly shows actual student counts: 5th A displays 58 students (from students_shital_5th.json), other classes show their respective actual counts. Replaced hardcoded fallback values with genuine uploaded data calculation. Fixed class/division parsing logic to handle multiple standard formats used in JSON data files. Student count accuracy now reflects actual uploaded class data across all SCSHS teacher reports.

🔒 AUTOMATIC BACKUP SYSTEM IMPLEMENTED AND TESTED: "kahi navin tab banvle, new card kahi chnges tar automatic backup sysytm madhe yayala pahije complit site backup hvyala pahije" - COMPLETE AUTOMATIC BACKUP SYSTEM successfully implemented! Features: (1) Automatic backup triggers on all changes: new tabs/cards creation, student data uploads, marks saving (Ghatak/First/Second term), new department creation, database updates. (2) Smart timing: Every 2 hours automatic backup with change detection system, background thread execution (doesn't slow main system). (3) Complete backup coverage: Full database (Teachers, Students, Alumni), temp_uploads directory, student_marks directory, templates & static files, configuration files, complete site state capture. (4) Status API: /api/auto-backup-status provides real-time system status, backup statistics, next backup timing, change tracking. System automatically captures ANY new tabs/cards/departments without manual intervention. ZIP backup files created with timestamp naming (SSM_AUTO_BACKUP_YYYYMMDD_HHMMSS.zip). Production-tested and confirmed working with API response showing 🟢 ACTIVE status. Complete site state preservation guaranteed for all future changes!

## System Architecture

### Backend
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production)
- **Authentication**: Flask-Login for session management, with departmental login forms and password authentication.
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting, Settings Management, Demand & Purchase Management, Stock Management, Alumni Management, Teacher Management, Meeting Management, Social Media Management.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, multi-departmental support, and dynamic department activation/deactivation.
- **Design Patterns**: Separation of Concerns, with organizational website, fee system, and student report system integrated via external links or internal routing.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing, 2-hour intervals, comprehensive coverage (database + files + configurations), ZIP archival, status monitoring API, and production-tested reliability.

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808), complemented by specific departmental themes (e.g., Space theme for Vedayan Science Center).
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, and professional visual styling with gradient effects and organized tab structures. UI stability and preservation of tab states across sessions are prioritized. Business card authentication systems and compact admin login boxes are implemented. Live date-time display with Marathi format in a professional digital clock design is integrated. Header layout includes a professional logo, main title, and a notification button.
- **Key Functionality**: Direct links to "आहवाल केंद्र" and "गुण नोंदणी" on the main dashboard. Bulk student deletion with checkboxes and tab-specific isolation. Tab-isolated student management for exam-specific participation. Tab state preservation after student deletion. Comprehensive bulk PDF download and selective PDF download functionality with progress tracking. Streamlined UI by removing unnecessary month selection dropdowns. Accurate unit test marks display and marks clear functionality with data isolation between exam types.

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
- Drizzle ORM (compatibility layer)

### APIs/Services
- Twilio (for SMS notifications)
- Google Fonts (for typography)
- Custom internal APIs for data submission and retrieval (e.g., `/api/submit-coordination-topic`, `/api/upload-timetable-excel`, `/api/submit-social-media`, `/api/get-recent-changes`, `/api/mark-changes-read`, `/api/save-ghatak-marks`, `/api/get-unit-test-marks`, `/delete-student-marks/`, `/api/auto-backup-status`)
- External Student Report System (integrated via internal routing)

### Domain Configuration
- Primary access via: `https://ssmportal.net`
- Backup URL: `https://sanskruti-educational-system-martandmayank12.replit.app`