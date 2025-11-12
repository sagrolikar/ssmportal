## Recent Changes
**November 12, 2025:**
- **🏆 Best 3 Students Table**: Added "वर्गातील उत्तम ३ विद्यार्थी" table to प्रथम सत्र and द्वितीय सत्र full class reports. Automatically calculates and displays top 3 students with subject-wise marks, total marks, and percentage. Table appears after main marks table with proper formatting and color coding (green for first term, blue for second term).
- **✍️ Signature Section**: Added professional signature section at bottom of both term reports with designated spaces for वर्ग शिक्षक (Class Teacher), पर्यवेक्षक (Supervisor), and मुख्याध्यापक (Principal). Names automatically populate from teacher profile and system configuration. Section includes proper spacing and borders for physical signatures.
- **📊 Report Structure Enhancement**: Full class reports now match घटक चाचणी format with: Main marks table → Statistics section → Best 3 Students table → Signature section. Works universally for all 9th-12th classes and divisions (A-F).

**November 11, 2025:**
- **📊 Full Class Reports**: Added "पूर्ण वर्गाचा अहवाल" button for प्रथम सत्र and द्वितीय सत्र exams (similar to घटक चाचणी). Shows complete class report with all students' marks in table format including subject-wise marks, total, percentage, grade, and result with pass/fail statistics. Removed अनुक्रमांक column, Roll No. appears as first column.
- **🎓 New Grade Scale (1st-10th Classes)**: Updated progress card grade calculation to new 7-tier system: 91-100 (A+), 81-90 (A), 71-80 (B+), 61-70 (B), 51-60 (C+), 41-50 (C), 31-40 (D). Applies to all 1st-10th classes across all divisions.
- **📚 9th-10th Subject Combinations**: Progress cards now combine गणित भाग १ + गणित भाग २ as "गणित" and विज्ञान भाग १ + विज्ञान भाग २ as "विज्ञान" with combined marks and calculated grades for all 9th-10th divisions.
- **📚 5th Class Subject Combination**: Progress cards now combine परिसर अ.१ + परिसर अ.२ marks as single "सा. शास्त्र" subject (using Column 14 totals) for all 5th class divisions. Individual परिसर subjects no longer appear separately in progress reports.
- **🔄 Marathi to English Grade Conversion**: All अकारिक system grades (अ 1, अ 2, ब 1, etc.) automatically convert to English equivalents (A, B, C, D) in progress cards for consistent reporting across all 1st-8th classes.
- **🔧 Subject Management Dropdown Fix**: Fixed issue where old/inactive subjects appeared in गुण नोंदणी dropdown. Now only shows subjects active in Subject Management for selected exam type (प्रथम सत्र, द्वितीय सत्र, घटक चाचणी).
- **🎯 Grade Badge Integration**: Fixed grade display issue in अकारिक संकलित मूल्यमापन print reports. Column 16 (श्रेणी) badge now properly saves to database and displays in print templates. JavaScript captures auto-calculated grade badge text (अ 1, अ 2, ब 1, etc.) based on percentage and saves to AkarikSankalitMarks.grade field. Backend debug logging added for verification. Fix applies to both प्रथम सत्र and द्वितीय सत्र tabs, working for all classes 1st-8th with all divisions.
- **📊 Column 17 Rank Display Fix**: Changed rank capture from input field to `.rank-display` strong tag selector for consistency with grade badge pattern. Both first and second term save functions now properly capture rank from display element instead of non-existent input field.
- **🔍 Debug Logging**: Added comprehensive debug logs in JavaScript (browser console) and Python backend to track grade capture flow: UI badge → JavaScript → Backend → Database → Print template.

**November 03, 2025:**
- **📋 Progress Report Card Template**: Created new school register format progress report card for First & Second Term exams. Individual student PDF buttons in आहवाल केंद्र now generate professional progress reports with student info section, subject-wise marks table (Max/Obtained/Grade columns for First Terminal, Half Yearly, and Annual exams), result section with Pass/Fail status, percentage, division, and rank, and signature section for parents, teacher, and principal. Route: `/school-reports/progress-report/<roll_no>?exam_type=first/second&download=pdf`
- **📊 SMS Sheet Subject Ordering Fix (9E Class)**: Fixed Social Media tab's filtered SMS sheet route (`/sms-sheet/filtered`) where subjects were displaying in alphabetical order instead of proper Subject Management configuration order. Now uses Subject Management subject order with fallback order (इंग्रजी, गणित, मराठी, विज्ञान, सा.शास्त्र, हिंदी/संस्कृत) for all classes including 9E.
- **🔧 Subject Management Integration**: Both main SMS route and filtered route now consistently load subject order from Subject Management table with proper fallback mechanism.

**October 03, 2025:**
- **🎨 Arts/COLLAGE Division Support**: Added "आर्ट (Arts)" option to Subject Management division dropdown. System now fully supports COLLAGE division (Arts stream) for 11th & 12th standards with proper normalization across all modules.
- **👨‍🏫 Teacher Assignment Updates**: 
  - **gopal** teacher: Updated from "11th A" to "11th COLLAGE" (9 subjects: मराठी, English, इतिहास, राज्यशास्त्र, अर्थशास्त्र, पर्यावरण, शा. शिक्षण, समाजशास्त्र)
  - **ganesh** teacher: Updated from "12th A" to "12th COLLAGE" (8 subjects: same as 11th minus पर्यावरण)
- **📚 Subject Replication**: Successfully copied all 11th COLLAGE Arts subjects to 12th COLLAGE division for consistent curriculum across both years.
- **🔧 Session Fix**: Fixed issue where subject display was filtered by teacher's old class assignment. Teachers must logout/login after class assignment changes to refresh session data.
- **🎯 Dynamic Total Marks in PDF**: Fixed "एकूण गुण" column in Top 4 students table to use user-defined total marks from "टक्केवारी गणना साठी एकूण गुण" input box instead of hardcoded 120. Now correctly displays 100 (or any user-specified value) in घटक चाचणी PDF reports.
- **📄 PDF Column Position Fix**: Fixed PDF generation bug where adding श्रेणी (Grade) column caused table data misalignment. Updated all cell position references to accommodate new column structure with checkbox and buttons removal. Statistics table (PASS/FAIL counts) and ranking section now read correct columns.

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
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, multi-departmental support, and dynamic department activation/deactivation. Includes intelligent marks preservation, percentage calculation with user-defined total marks, and smart reactivation of soft-deleted subjects.
- **Design Patterns**: Separation of Concerns, with organizational website, fee system, and student report system integrated.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing (every 2 hours), comprehensive coverage (database, files, configurations), and ZIP archival.
- **SMS Sheet Generation**: Dual-route architecture with consistent subject ordering - main route (`/sms-sheet/<class>/<division>`) and filtered route (`/sms-sheet/filtered` for Social Media tab) both use Subject Management configuration with intelligent fallback ordering.

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808), complemented by specific departmental themes (e.g., Space theme for Vedayan Science Center).
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, professional visual styling with gradients and organized tabs. UI stability and preservation of tab states are prioritized. Business card authentication systems, compact admin login boxes, and live date-time display with Marathi format are integrated. Header includes logo, title, and notification button. Color-coded badges for grades and consistent supervisor names in PDF reports.
- **Key Functionality**: Direct links to "आहवाल केंद्र" and "गुण नोंदणी" on the main dashboard. Bulk student deletion with checkboxes and tab-specific isolation. Comprehensive bulk and selective PDF download functionality with progress tracking. Streamlined UI by removing unnecessary month selection dropdowns. Accurate unit test marks display and clear functionality with data isolation. Support for full educational spectrum (1st-12th, A-F divisions + HSC_VOCATIONAL, BBA, COLLAGE/Arts streams).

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
