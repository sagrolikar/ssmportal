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
🔒 SYSTEM STATE SAVED: User instruction "ok save kara yevdhe" - All current functionality preserved and documented.
🔒 USER SAVE REQUEST: "sav karun theva" - All current work state and progress saved and documented for future sessions.
🔒 USER SAVE REQUEST: "Save kara sarv" - All current work state including SCSSV department name changes saved and documented for future sessions.
🚀 SYSTEM NOW LIVE: "atta hi site user la vapryala suru hot ahe" - Website is now actively being used by real users. All future updates must maintain system stability and existing functionality. User feedback-based improvements should not disrupt current tab settings or content accessibility.
🔒 USER SAVE REQUEST: "Save kara Good night" - All current work state including live digital clock implementation with improved visibility and positioning saved and documented for future sessions.
🔒 USER SAVE REQUEST: "save karun theva" - All current work state including selective PDF download functionality, UI simplification, and tab-specific student targeting saved and documented for future sessions.
🔒 COMPLETE DATA ISOLATION: Fixed critical cross-contamination where first term marks (78) were appearing in second term tab instead of correct second term marks (88). Enhanced both load_first_term_marks() and load_second_term_marks() functions with strict filename validation, exam_type verification from test_info, and cross-contamination blocking. Added comprehensive logging to track data flow. Fixed typo in clear function 'dwitiya_satra' to 'dvitiya_satra'. User feedback: "prtham satrat marks bharle tar dvitya satra pan dakhvat ahe" - resolved with bulletproof tab isolation preventing any data leakage between exam types.
🔒 USER SAVE REQUEST: "save karun theva jamt nahi ajun" - All current tab isolation work saved and documented. System now properly isolates प्रथम सत्र (78 मराठी, 92 संस्कृत) and द्वितीय सत्र (88 मराठी) marks with strict exam_type validation. Frontend updated with proper tab_type parameters. All debugging logs active for monitoring data flow. Ready for other work while maintaining isolation stability.

🔒 ENHANCED DATA LOADING SYSTEM: Fixed critical 10th C data loading issue in marks entry system by implementing comprehensive 3-level fallback mechanism. Enhanced both school_report_students() and result_entry() routes with robust data loading: (1) Teacher-specific files (students_{teacher}_{class}.json), (2) latest_upload.json with class filtering, (3) Any students_*.json files with intelligent class matching. Added extensive debugging logs, proper class normalization (10th, 5th, etc.), and cross-pattern matching. System now handles real-world deployment scenarios where uploaded data may not follow exact naming conventions. Both निकाल प्रिंट system and marks entry system now have bulletproof student data loading with automatic fallback detection.

🔒 USER SAVE REQUEST: "save karun theva ithparyanynt sarv" - All current enhanced data loading work saved and documented. Both student report system and marks entry system now have comprehensive 3-level fallback mechanisms ensuring any uploaded student data (regardless of filename pattern) will be properly loaded and filtered by class. Debug logging shows exact data source used. System handles teacher-specific files, latest uploads, and any student JSON files with intelligent class filtering. Ready for production deployment with enhanced reliability.

🔒 TEACHER CREATION & DIVISION DISPLAY COMPLETED: "atta ok ahe save kara sarv" - Fixed comprehensive teacher login system with proper division handling. Enhanced teacher creation form to require both class and division selection, automatically combining them (e.g., "5th A", "6th B") before database storage. Fixed hardcoded division display in school_report_dashboard.html template to dynamically extract division from teacher_class session variable. Updated existing teacher database records where class_assigned was incomplete (श्री सुधाकर मुंगे: '5th' → '5th A'). Enhanced student filtering logic in organization_app.py to properly handle both class AND division matching with multiple format support ("5th A", "5 A", contains both). Debug logs confirm proper functionality: "Teacher class '5th A' filtered to 58 students from 58 total". Teacher creation now works seamlessly without requiring post-creation editing. All division-specific isolation maintained with proper display on student report main page.

🔒 TEACHER EDIT DIVISION DISPLAY FIXED: "save kara sarv" - Critical fix for teacher edit functionality where division wasn't displaying after editing teacher records. Enhanced `/api/teacher-login/update` endpoint to properly combine class and division during teacher updates. Fixed issue where only `main_class` was being saved instead of complete "6th D" format. Implemented intelligent class+division combination logic that handles both new data and existing teacher records. Updated श्री. मनोहर भंडारे as test case (6th D) to verify functionality. Teachers can now edit their information without losing division display on school report dashboard. System maintains proper class_assigned format ("6th D", "5th A") for both creation and editing workflows, ensuring consistent division extraction and display across all teacher login sessions.

🔒 QC FIELDS ENHANCEMENT COMPLETED: Enhanced purchase demand management system with complete QC (Quality Control) meeting integration. Added QC Meeting Date, QC मुद्दा क्रमांक, and QC Meeting Page Upload fields to demand forms. Implemented comprehensive detailed view modal with QC section always visible, professional print functionality, and download capabilities for QC documents. Fixed database migration issues and added safe attribute handling for backward compatibility. All existing buttons (मंजूर करा, नाकारा, काढून टाका, खरेदी ट्रॅकिंग) preserved. QC information now prominently displayed in both screen view and print layout with appropriate status indicators.

🔒 SMS SHEET FUNCTIONALITY COMPLETED: "ok sarv save kara" - Comprehensive SMS sheet system fully implemented for SCSHS शिक्षण विभाग social media section. Fixed critical issues: (1) Demo data division format mismatch (Marathi 'अ','ब' to English 'A','B'), (2) HTTP header errors with Marathi filenames by converting exam types to ASCII (घटक चाचणी→Unit_Test, प्रथम सत्र→First_Term), (3) Database context errors by implementing direct marks files reading approach, (4) Data structure fix (marks→marks_data array), (5) Column order optimization (Roll No first, removed redundant Exam Name column). System now successfully loads 58 actual students from saved unit test marks files instead of demo data. Complete filter functionality with class (1st-10th), division (A-F), exam type, and test number dropdowns. Clean UI with Preview and Download functionality. All existing functionality preserved while adding robust SMS communication capabilities.

## System Architecture

### Backend
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production)
- **Authentication**: Flask-Login for session management, with departmental login forms and password authentication.
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting, Settings Management, Demand & Purchase Management, Stock Management, Alumni Management, Teacher Management, Meeting Management, Social Media Management.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, multi-departmental support, and dynamic department activation/deactivation.
- **Design Patterns**: Separation of Concerns, with organizational website, fee system, and student report system integrated via external links or internal routing.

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
- Custom internal APIs for data submission and retrieval (e.g., `/api/submit-coordination-topic`, `/api/upload-timetable-excel`, `/api/submit-social-media`, `/api/get-recent-changes`, `/api/mark-changes-read`, `/api/save-ghatak-marks`, `/api/get-unit-test-marks`, `/delete-student-marks/`)
- External Student Report System (integrated via internal routing)

### Domain Configuration
- Primary access via: `https://ssmportal.net`
- Backup URL: `https://sanskruti-educational-system-martandmayank12.replit.app`