# Fee Management System - Replit Documentation

## Overview
This project is a comprehensive fee management system for educational institutions, designed for संस्कृति संवर्धन मंडळ (Cultural Development Association). Its primary purpose is to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. Key capabilities include support for multiple fee types and payment modes, localized features like dual receipt printing and Marathi language support. The business vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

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
🎯 ACCESSIBILITY UPDATE: Added direct "आहवाल केंद्र" and "गुण नोंदणी" links to main dashboard for easier access without navigation complexity. User feedback: "nemke kuthe ahe mala disat nahi आहवाल केंद्र" - addressed by making report center directly visible on main dashboard.
✅ BULK DELETE FEATURE: Added multiple student selection and deletion functionality with checkboxes in Unit Test reports. Features include: Select All checkbox, bulk delete button with count display, tab-specific deletion (only affects active tab), confirmation dialogs, visual feedback, and proper error handling. User request: "अनुक्रमांक च्या बाजूला एक चेकबॉक्स द्या जेणे multiple student एकच वेळी delete करता येईल" - implemented for घटक चाचणी tab with strict tab isolation.
🔧 EXAM-SPECIFIC PARTICIPATION: Implemented tab-isolated student management system with separate participation files for each exam type (unit_test_1-4, first_exam, second_exam). Master student list remains intact while exam-specific deletions only affect the target exam participation. Backend modified to accept Exam-Type header for targeted deletions. Frontend JavaScript updated to pass current exam type dynamically. User concern: "mi mhanalo hoto na itar tab madhun dilet hou naye" - resolved with architectural separation of exam data.
🔧 TAB STATE PRESERVATION: Fixed student delete functionality to maintain current exam tab instead of redirecting to first tab. User feedback: "student delete kele ki parat prathm satra tab var jata ahe" - now stays on active tab (घटक चाचणी, द्वितीय सत्र, etc.) after deletion with smart tab data refresh.
✅ BULK DELETE FOR STUDENT MANAGEMENT: Added comprehensive bulk delete functionality to the main Student Management page (/school-reports/students) with checkboxes for multi-student selection, "Select All" functionality, confirmation dialogs, and smart cleanup of both main data and exam participation files to prevent orphaned references. Distinct from exam report bulk delete - this deletes actual student records from the system.
🎯 PRINT FORMAT ENHANCEMENT: Enhanced आहवाल केंद्र print functionality for प्रथम सत्र and द्वितीय सत्र with attractive A4 format showing 2 copies per page. Based on user sample image, implemented professional school report card design with proper headers, student information tables, marks table matching school format, attendance section, and signature areas. Print format includes school logo, UDISE number, and maintains proper spacing for A4 printing. User request: "ahaval madhe print la click kelyavar ase yave pratham satra v dvitya satra he ek sample ahe" - implemented with professional design matching actual school certificates.
✅ BEAUTIFUL RESULT CARD IMPLEMENTATION: Successfully created professional result card format exactly matching user's sample image. Features include red gradient "RESULT CARD" header, school information with registration details, comprehensive subject table with Sr.#/Subjects/Full Marks/Marks Obtained/Observation columns, discipline and cleanliness tracking sections, teacher and principal signature areas. Fixed all template syntax errors, enhanced data validation for first/second term marks reading, implemented dynamic exam type detection, and integrated with existing Print button functionality without adding extra buttons. User request: "ek akarshak result card banva jase ghataj chachani sathi banvle tase" - delivered with exact professional format matching provided sample.
✅ BULK PDF DOWNLOAD IMPLEMENTATION: Added comprehensive bulk download functionality to both प्रथम सत्र and द्वितीय सत्र sections with "सर्व PDF डाउनलोड" buttons. Features include tab-specific student targeting (fixed from 522 to correct 58 students for 5th A), progress tracking, combined PDF view in new window, professional loading states, and accurate exam type detection. Removed duplicate school headers from result cards for clean A5 format. User feedback: "522 student mhanta ahe evdhe student 5th A class madhe 58 student ahet na pratham satrache only" - resolved with precise tab targeting and table-specific student selection.
✅ SELECTIVE PDF DOWNLOAD FEATURE: Implemented checkbox-based selective download system allowing users to choose specific students for PDF generation instead of downloading all students. Features include checkbox selection integration with existing bulk delete system, dynamic button enabling/disabling based on selection, visual feedback with count display, progress tracking during generation, and seamless integration with existing result card format. User request: "ek kam kara sarv pdf button chya evji multipale selection student ase mhana ani selected student ekach veli pdf downlode karata yave" - delivered with intuitive multi-select functionality.
🎨 UI SIMPLIFICATION: Removed month selection dropdown from both प्रथम सत्र and द्वितीय सत्र sections to streamline the interface. Adjusted column layout from 3-column to 2-column design (class selection and year selection, plus marks clear button). User feedback: "he mahina nivda chi garaj nahi kadun taka pratham satra ani dvitya satra madun" - simplified interface by removing unnecessary month filters.
🔒 USER SAVE REQUEST: "save karun theva" - All current work state including selective PDF download functionality, UI simplification, and tab-specific student targeting saved and documented for future sessions.
🔧 UNIT TEST MARKS DISPLAY FIX: Fixed critical tab switching issue where घटक चाचणी आहवाल tab was incorrectly displaying प्रथम सत्र marks instead of actual unit test marks. Replaced hardcoded table with dynamic report generation system that loads real saved marks from JSON files. Added API endpoint `/api/get-unit-test-marks` to fetch actual unit test data, modified frontend to show subject-specific controls, and implemented proper grade calculations for unit test marks. User feedback: "ghatak chachni che mark bharle tari ahval madhe dakhvat nahit" - resolved with comprehensive data isolation between exam types.
✅ MARKS CLEAR FUNCTIONALITY FIX: Fixed critical issue where marks clear operation was showing cached data instead of empty tables. Completely removed demo/fallback data from आहवाल केंद्र system, deleted test files causing cached display, and ensured marks clear properly returns empty student lists. User feedback: "marks clier kele tari dakhvat ahe" - resolved by eliminating all synthetic data and implementing true real-time data clearing.
🔧 TAB ISOLATION FIX: Resolved 4 critical cross-tab issues: (1) Individual student delete now only affects current tab marks via new `/delete-student-marks/` endpoint with Tab-Type header, (2) Clear marks functionality separated per tab (clearAllMarksFirstTerm, clearAllMarksSecondTerm, clearAllMarksUnitTest), (3) Delete confirmation now explicitly states tab-specific deletion, (4) Backend strictly isolates marks deletion by tab prefix (first_term_, second_term_, ghatak_). User feedback: "pratham satra ek student clear kele tar dvitya satra madhi sarv data clear jhale" - resolved with complete tab isolation architecture.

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
- Custom internal APIs for data submission and retrieval (e.g., /api/submit-coordination-topic, /api/upload-timetable-excel, /api/submit-social-media, /api/get-recent-changes, /api/mark-changes-read, /api/save-ghatak-marks)
- External Student Report System (integrated via internal routing)

### Domain Configuration
- Primary access via: https://ssmportal.net
- Backup URL: https://sanskruti-educational-system-martandmayank12.replit.app