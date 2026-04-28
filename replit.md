## Overview
This project is a comprehensive fee management and administrative system for educational institutions under the umbrella of संस्कृति संवर्धन मंडळ (Cultural Development Association). Its primary purpose is to streamline administrative tasks, manage student data, facilitate fee collection, generate receipts, and provide extensive academic reporting, including detailed class statistics and progress cards. The system supports multiple fee types and payment modes, offers localized features like dual receipt printing and Marathi language support, and aims to centralize various organizational management aspects across academic, financial, and administrative operations to foster efficient growth and social development initiatives.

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
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting (detailed class statistics, progress cards, SMS sheets), Settings, Demand & Purchase, Stock, Alumni, Teacher, Meeting, Social Media.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (Marathi support), SMS notifications, comprehensive reporting, school branding, QR code generation, class-based access control, multi-departmental support, dynamic department activation/deactivation. Includes intelligent marks preservation, percentage calculation, smart reactivation of soft-deleted subjects, automatic best student and comprehensive class statistics generation.
- **Design Patterns**: Separation of Concerns, integrating organizational website, fee system, and student report system.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing (every 2 hours), comprehensive coverage (database, files, configurations), and ZIP archival.
- **SMS Sheet Generation**: Dual-route architecture with consistent subject ordering from Subject Management configuration with intelligent fallback ordering and dynamic subject combination logic (e.g., Math 1+2 = Math). Fixed class number matching (e.g., "3rd" → "3") for proper filtering.
- **Progress Card Fallback**: When Subject Management is not configured for a class, system auto-generates subjects from marks data (supports JBS 1st-8th grades without manual Subject Management setup).

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design, complemented by specific departmental themes.
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, professional visual styling. UI stability and preservation of tab states are prioritized. Features include business card authentication, compact admin login boxes, live date-time display with Marathi format, color-coded badges for grades, and professional signature sections in reports.
- **Key Functionality**: Direct links on dashboard, bulk student deletion, comprehensive bulk and selective PDF download functionality with progress tracking. Supports full educational spectrum (1st-12th, A-F divisions + HSC_VOCATIONAL, BBA, COLLAGE/Arts streams). Sub-department filtering and filtered Excel exports in warehouse management.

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
## December 19, 2025 Changes
- Added "मंजूर झालेल्या वस्तूंची विभगात नोंद" section in SANTHA warehouse tab
- Enables direct entry of approved items to any department's stock without requiring department-side entry
- Form includes: विभाग, उप-विभाग (dynamic loading), वस्तूचे नाव, श्रेणी, संख्या, एकक, दर, खरेदी दिनांक, पुरवठादार, स्थिती, स्थान, टिप्पणी
- Auto-calculates total value (संख्या × दर)
- Shows visible on-page success message (green box in center) instead of browser pop-up
- All approved items automatically tagged with "मंजूर मागणी - SANTHA खरेदी समिती द्वारे" remark

## December 22, 2025 Changes
- Increased "वस्तूचे नाव" field size in demand forms - changed from single-line input to multi-line textarea (4 rows)
- Allows multiple items to be entered at once in demand requests
- Updated both department demand form and hostel demand form

## December 23, 2025 Changes
- Added खरेदी दिनांक (Purchase Date) and स्थान (Location) columns to stock table display across ALL departments
- Fixed Excel export to include खरेदी दिनांक column
- Fixed Excel upload - खरेदी दिनांक was not being read/saved from uploaded files, now properly parses and saves purchase date
- Fixed column mapping issue - खरेदी दिनांक was incorrectly showing upload दिनांक data, now shows correct purchase date
- Updated all stock display functions (loadUniversalStock, displayStockItems, loadHealthStock) with proper 12-column layout
- Stock table now shows: अ.क्र., वस्तूचे नाव, श्रेणी, संख्या, एकक, दर/एकक, एकूण मूल्य, स्थिती, उप-विभाग, खरेदी दिनांक, स्थान, upload दिनांक
- Note: Existing data has blank खरेदी दिनांक (was not saved during old uploads). New uploads will save purchase date correctly.

## January 27, 2026 Changes
- Fixed SCSSV 7th A Marathi subject visibility - normalized subject names (MARTHI → Marathi) now match correctly in Subject Management filter
- Made subject matching case-insensitive across all student reports (1st-12th grades)
- Fixed Subject Management page showing empty for JBS and other departments - corrected standard suffix logic (1st, 2nd, 3rd handled properly)
- Added घटक चाचणी 1, 2, 3, 4 exam type options in Subject Management dropdown for unit test tracking
- Enhanced debug logging for Subject Management queries to track department isolation

## April 25, 2026 Changes
- Fixed SCSHS/SCSSV 9th class data crossing — added `department=current_dept` filter to 6 locations in organization_app.py: save_second_term_marks (save + check), delete_student_marks (tab-based and all-marks delete), get_second_term_marks API (single-subject and all-subjects), clear_tab_specific_marks, SecondTermMarks SMS sheet query
- Fixed extra "Mathematics" column in SCSSV 9th B पूर्ण वर्गाचा आहवाल: Added defensive duplicate-prevention in both first-term and second-term report combining logic (template now removes existing 'Mathematics'/'Science'/'Social Science' from subjects before pushing combined name, preventing any duplicate)
- Fixed server-side combining: Added skip conditions for raw 'Mathematics'/'Science'/'Social Science' subject names if they were already combined from parts (e.g., Maths 1+2 → Mathematics), preventing mark overwriting

## April 28, 2026 Changes (Session 2)
- Fixed "Internal Server Error" for bulk संचयिका and progress card downloads for classes: 5A, 5B, 5D, 6A, 7B, 7C, 7D, 8B, 8C, 8D, 8F
- Root cause: class_progress_pdf route used WeasyPrint to generate PDF for 50+ students — took too long and caused gunicorn worker timeout → 500 error
- Fix: class_progress_pdf now returns print-friendly HTML (like sanchyika does) instead of running WeasyPrint. Users can print from browser using the "Print" button.
- Added proper try/except error handler around the main student loop in class_progress_pdf with detailed error reporting
- Removed verbose DEBUG print statements from sanchaika_all route (were flooding server logs)
- All fixes are code-only; no data was modified

## April 28, 2026 Changes (Session 4)
- Fixed 'परिसर अ.१ व २' not showing in sanchyika and progress card for 5th A and 5th D
- Root cause: second term for 5th A and 5th D stores परिसर as pre-combined 'परिसर अ.१ व २' (not as separate 'परिसर अ.१' and 'परिसर अ.२'). All combining logic only handled the separate variant.
- Fix locations (5 places in organization_app.py, code-only, no data modified):
  1. Individual sanchyika route: renamed 'परिसर अ.१ व २' → 'परिसर अ.' in marks dicts after existing combining block
  2. Bulk sanchyika route: same rename fix
  3. Individual progress card fallback path: changed from removing 'परिसर अ.१ व २' to renaming it 'परिसर अ.'
  4. Bulk progress card build_subjects Subject Management path: pre-processes marks_dict to map 'परिसर अ.१ व २' → 'परिसर अ.१' before the subject loop
  5. Bulk progress card build_subjects fallback path: added 'परिसर अ.१ व २' condition treating it as combined परिसर (parisar_1)
- Same fix also covers build_subjects_for_term (individual progress card Subject Management path)

## April 28, 2026 Changes (Session 3)
- Fixed SCSHS 5th B संचयिका total mismatch: DB has both 'हिंदी' (88) AND 'हिंदी/संस्कृत' (84); old code wrongly excluded 'हिंदी/संस्कृत' and kept 'हिंदी'. Now correctly: keep 'हिंदी/संस्कृत', remove raw 'हिंदी' when combined version exists.
- Fixed sanchyika total calculation: Now sums only subjects that are actually in the display set (subjects variable), matching progress card totals exactly.
- Fixed SCSSV History/Geography not combining in sanchyika (6th-8th): Added English name variants (History/Geography/HISTORY/GEOGRAPHY) to combining logic → combined as 'History & Geography'.
- Fixed SCSSV History/Geography not combining in progress card (build_subjects): Both Subject Management path and fallback path now handle English subject names. Combined name = 'History & Geography' for English, 'इतिहास व भूगोल' for Marathi.
- Fixed school address showing wrong (SCSHS) for SCSSV department in संचयिका and bulk sanchyika: Added SCSSV case ('Shri Chhatrapati Shivaji Sainiki Vidyalaya, Sagroli Dist. Nanded 431731') in both school address blocks.
- All fixes are code-only; no data was modified.
