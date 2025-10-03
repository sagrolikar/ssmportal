## Overview
This project is a comprehensive fee management system for educational institutions, specifically designed for संस्कृति संवर्धन मंडळ (Cultural Development Association). Its primary purpose is to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. Key capabilities include support for multiple fee types and payment modes, localized features like dual receipt printing and Marathi language support. The business vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

## Recent Changes
**October 03, 2025:**
- **🎯 टक्केवारी Calculation Fix**: Fixed percentage and pass/fail logic to use user-defined total marks from "टक्केवारी गणना साठी एकूण गुण" input box. Previously hardcoded to 120, now dynamically uses value from input box (100, 120, etc.). Backend accepts total_marks parameter, frontend passes it in API calls. Input box changes trigger server data reload for accurate recalculation.
- **📊 घटक चाचणी Grade & Result Fix**: Fixed परिणाम (Result) column displaying grade emojis instead of proper text. Added separate श्रेणी (Grade) column with proper color-coded badges (A+/A=green, B+/B=blue, C+/C=yellow, D=red) and fixed परिणाम column to correctly show "उत्तीर्ण"/"अनुत्तीर्ण" text. Backend now calculates and sends both grade and result fields for घटक चाचणी reports.
- **📚 Complete Class & Division Range Support (1st-12th, A-F + Vocational Streams)**: Extended Subject Management to support full educational spectrum from 1st to 12th class and divisions A to F, plus special vocational/college streams (HSC Vocational, BBA, Collage). Previously limited to 5th-10th (A-C), now supports complete range 1st-12th with regular divisions A-F and vocational streams for comprehensive primary school through college integration. Updated both frontend (report_subjects.html) and backend validation (organization_app.py).
- **🔄 Subject Re-add After Delete**: Implemented smart reactivation logic - deleted subjects can now be re-added successfully. System automatically reactivates soft-deleted subjects instead of showing "already exists" error, preserving any existing marks data.

**October 01, 2025:**
- **🎯 Class-Based Supervisor Name System**: Implemented comprehensive class-based supervisor name logic across ALL PDF generation routes. Classes 5th & 7th now display "श्री. प्रल्हाद नरडेवाड" as पर्यवेक्षक, while all other classes show "श्री. विकास देसाई". Backend uses regex-based class extraction supporting all formats (7th A, 7 A, Std 7, etc.). Frontend JavaScript mirrors backend logic for client-side PDF generation (Unit Test tab blue PDF button). Server-side PDFs (Comprehensive Class Reports) and client-side PDFs now consistently apply supervisor names based on class.
- **⚡ आहवाल Performance Optimization**: Resolved critical N+1 query problem causing slow report loading. Implemented single-query cache system that loads all marks for entire class in ONE database query instead of individual queries per student. Optimization applied across all three report types (घटक चाचणी, प्रथम सत्र, द्वितीय सत्र). Performance improved from 432 queries (54 students × 8 subjects) to just 1 query per report load.
- **Subject Management Template Fix**: Fixed template crash in Subject Management page caused by None values in created_at and code fields. Added conditional checks and updated 208 subjects with current timestamps.
- **घटक चाचणी Subject Setup**: Added 6 standard subjects (मराठी, इंग्रजी, गणित, विज्ञान/परिसर अ.१, सा. शास्त्र/परिसर अ.२/v1/v3, हिंदी/संस्कृत) for घटक चाचणी 1-4 across all classes 5th-10th (divisions A-F). Total 216 subject configurations added to database.
- **आहवाल Loading Fixes**: Fixed घटक चाचणी आहवाल not loading - removed hardcoded '5th A' and implemented dynamic class extraction from teacher session. Fixed संपूर्ण वर्गीय आहवाल PDF error by adding missing percentage fields to overall_totals dict (attendance_percentage, pass_percentage, fail_percentage).
- **टक्केवारी गणना UI Enhancement**: Added "टक्केवारी गणना साठी एकूण गुण" input box to प्रथम सत्र and द्वितीय सत्र tabs (matching existing घटक चाचणी functionality) for customizable percentage calculation (default: 120 marks, range: 50-300).
- **Smart Marks Re-linking System**: Implemented automatic marks preservation when student data is edited and re-uploaded. System uses multi-tier confidence scoring (Exact match, Roll-stable, Name-exact, Token-match, Fuzzy) to intelligently match edited student records to existing marks.
- **Excel Download/Upload Format Fix**: Fixed format mismatch between downloaded and uploaded Excel files. Download now separates Class and Division into two columns for seamless re-upload compatibility.
- **Transaction Safety**: Added complete database transaction handling with rollback on failures, ensuring data integrity during marks re-linking operations.
- **Conflict Resolution**: Implemented smart conflict detection to prevent unique constraint violations when updating marks with edited student information.
- **Database-First Download**: Fixed Excel download to read from StudentData database table instead of JSON files, ensuring updated student information (edited names, mobile numbers) appears correctly in downloads.
- **Column Mapping Fix**: Fixed critical upload bug where missing Division column caused GR number to be incorrectly read as division, corrupting student data. Now uses strict column detection with no fallbacks for division field.
- **Corrupted Data Recovery**: Added automatic cleanup for corrupted standard data in download (e.g., "7 A 27195" → "7 A"), ensuring clean Excel files even when database contains corrupted entries.

**September 22, 2025:**
- **SMS Sheet Complete Overhaul**: Rebuilt SMS functionality with database integration for real mobile numbers and proper class-wise filtering.
- **Real Mobile Number Integration**: Fixed mobile number extraction from uploaded Excel data stored in student_data table, eliminating artificial demo numbers.
- **Advanced Class Filtering**: Implemented table-level division filtering using student_data.division instead of parsing individual student JSON fields.
- **Excel Download Fix**: Resolved HTTP header encoding issues by implementing safe filename generation for Marathi characters in exam types.
- **Database Data Source**: SMS sheets now pull from student_data table with 1700+ students across all classes, ensuring real student information.
- **Division Detection Fix**: Fixed filtering for classes like 5th A, 5th C, 6th A where division wasn't being detected from individual student records.

**September 10, 2025:**
- **Universal Class Statistics Fix**: Modified `calculate_class_statistics_from_session()` function to use universal file search patterns instead of teacher-specific usernames. This ensures consistent student counts across all classes in वर्ग घोषवारा PDFs.
- **Unit Test Heading Update**: Changed "घटक चाचणी" to "घटक चाचणी क्रमांक 1" in PDF headers.
- **Percentage Calculation Fix**: Implemented correct formula (valid marks ÷ 120 × 100) for absent students.
- **वर्ग घोषवारा Table**: Added subject-wise statistics table to individual student PDFs positioned before signature sections.
- **Rankings Table Removal**: Removed 1st, 2nd, 3rd, 4th rank table from comprehensive class reports as per user request.
- **Total Marks Column**: Removed from वर्ग घोषवारा table per user request.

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