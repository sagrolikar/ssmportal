## Overview
This project is a comprehensive fee management and administrative system designed for educational institutions under the 'संस्कृति संवर्धन मंडळ' (Cultural Development Association). It aims to centralize and streamline administrative tasks, manage student data, facilitate fee collection, generate receipts, and provide extensive academic reporting including class statistics and progress cards. The system supports various fee types, payment modes, and incorporates localized features such as dual receipt printing and Marathi language support. Its overarching goal is to foster efficient growth and support social development initiatives by unifying academic, financial, and administrative operations.

## User Preferences
Preferred communication style: Simple, everyday language.
Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
CRITICAL: Purchase logout should NOT redirect to main page - "nahi logout kelyavar mukhypage var jat ahe , tyachi garja nahi mukhypage sathi apan alredy button thevle ahe" (no need to go to main page after logout, we already have button for main page). System should stay in SANTHA dashboard and activate Admin tab.
CRITICAL: Department Isolation - "kuthlyahi vibhagat kahi changes kele ki itar vibhgatil cantent kiva settingla dhakka lagu naye" (changes made to any department should not affect content or settings of other departments). Maintain strict department segregation and avoid cross-department impact when implementing fixes.
CRITICAL: All student content, uploaded data, marks, and user information must remain completely safe during any future updates or changes. NO DATA DELETION allowed without explicit user permission. Backup procedures mandatory before any system modifications.

## System Architecture

### Backend
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production)
- **Authentication**: Flask-Login for session management, with departmental login forms and password authentication.
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting (detailed class statistics, progress cards, SMS sheets), Settings, Demand & Purchase, Stock, Alumni, Teacher, Meeting, Social Media.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export with Marathi support, SMS notifications, comprehensive reporting, school branding, QR code generation, class-based access control, multi-departmental support, dynamic department activation/deactivation, intelligent marks preservation, automatic best student and comprehensive class statistics generation.
- **Design Patterns**: Separation of Concerns, integrating organizational website, fee system, and student report system.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing (every 2 hours), comprehensive coverage (database, files, configurations), and ZIP archival.
- **SMS Sheet Generation**: Dual-route architecture with consistent subject ordering from Subject Management configuration with intelligent fallback ordering and dynamic subject combination logic. Fixed class number matching for proper filtering.
- **Progress Card Fallback**: Auto-generates subjects from marks data when Subject Management is not configured for a class.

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
## April 28, 2026 Changes (Session 7)
- SCSSV sanchyika 8th B first term all zeros fix: DB stores 'Marati' (typo) and 'Maths' in first term, 'Marathi' and 'Mathematics' in second term. Added SCSSV-specific normalization in both sanchyika route AND bulk progress card batch_load to rename these to canonical second-term names before display.
- SCSHS 8th F sanchyika first term हिंदी/संस्कृत zeros fix: DB stores 'हिंदी/संस्कृत' (no space) in first term and 'हिंदी/ संस्कृत' (with space) in second term. Old code was deleting the no-space marks instead of renaming — fixed to merge/rename preserving first term marks.
- Progress card bulk template: Increased font sizes in result/fee/signature sections to fill the gap below fee table (result-title 8.5→12px, result-tbl/fee-tbl 9→12px, grade-scale 7.5→10px, sig-tbl 8→11px, sig-line margin-top 10→16px).
- SCSSV 9th class Science combining fixed: pre-canonicalize Science I/II ↔ Science 1/2 and Maths I/II ↔ Maths 1/2 before averaging; bidirectional alias in build_subjects SM lookup.
- All fixes are code-only; no data modified.

## April 28, 2026 Changes (Session 6)
- Fixed SCSSV bulk progress card showing wrong school name: was 'श्री छत्रपती शिवाजी सैनिक विद्यालय', now correctly shows 'राजर्षी श्री छत्रपती शाहू सैनिकी विद्यालय' (matching bulk sanchyika). Also corrected English address in dept_school_names dict for SCSSV.
- Fixed SCSSV 9th class bulk progress card: Maths I + Maths II → Mathematics, Science I + Science II → Science now combining correctly. Was not combining because build_subjects only had Marathi subject patterns (गणित भाग १/२, विज्ञान भाग १/२). Added English variants (Maths I/II/1/2, Science I/II/1/2) to both Subject Management path AND fallback path in build_subjects. Combined output: 'Mathematics' and 'Science'.
- Fix is SCSSV 9th class only; no other department affected.
- All fixes are code-only; no data was modified.
