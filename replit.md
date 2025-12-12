## Recent Changes
**December 12, 2025:**
- **🗑️ Warehouse Bulk Delete**: Added bulk delete feature to warehouse stock management for all departments.
  - Checkbox column for each stock item with "Select All" header checkbox
  - "Delete Selected" button always visible at top (disabled when nothing selected, enabled when items selected)
  - Shows count of selected items in button
  - API endpoint `/api/bulk-delete-stock` handles multiple item deletion
- **🔧 subDept Error Fix**: Fixed JavaScript "subDept is not defined" error in renderMgmtStockItems function
- **🏠 Hostel Demand Name Fix**: Fixed hostel demands showing "SANTHA" instead of actual hostel names in खरेदी tab. API now stores full hostel name (e.g., "ANAND BALGRAM HOSTEL (वस्तीगृह)") directly in department field when `dept_code=SANTHA_HOSTEL`.
- **👨‍🏫 JBS Teacher Edit Fix**: Fixed teacher editing in JBS Prasashan tab - API now properly parses `class_assigned` into `main_class` and `divisions` fields.
- **🔧 Warehouse HTML Fix**: Resolved HTML corruption (7500+ chars of JavaScript in select attributes) in warehouse stock management section.
- **📋 QC Fields Mandatory**: Made QC Meeting Date and QC मुद्दा क्रमांक mandatory in demand forms for all departments.
- **⏳ Pending**: QC details save issue - form sends data but database save needs further debugging.

**December 10, 2025:**
- **🏭 Warehouse Sub-Department Filtering**: Complete overhaul of warehouse stock management section with sub-department filtering.
  - Server-side filtering via API `/api/stock/<dept>?location=<sub_dept>` for accurate data retrieval
  - Sub-department dropdown populated from `sub_departments` table via `/api/get-sub-departments/<dept>` API
  - "सर्व उप-विभाग" option shows all department items; specific sub-department shows filtered items only
  - Filter matches on `sub_department` field (exact match, case-insensitive)
- **📊 Filtered Excel Export**: Export function now respects sub-department filter - exports only filtered items, not entire department data
  - API endpoint `/api/export-department-stock/<dept>?location=<sub_dept>` supports filtered exports
- **🔧 JavaScript Function Fixes**: Fixed inline onchange handlers replaced with named functions defined before use to prevent undefined function errors

**November 26, 2025:**
- **🎓 11th/12th College Progress Card Fix**: Fixed Internal Server Error for college classes. Added COLLEGE/COLLAGE spelling variation handling in StudentData queries. Fixed `school_name` undefined error in demo student fallback.

**November 25, 2025:**
- **🏨 Guest House Dashboard Redesign**: Converted large card-based layout to SCSHS-style horizontal tabs. New tabs: पाहुणे नोंदणी, खोली व्यवस्थापन, ऑनलाइन बुकिंग, भोजन व्यवस्था, वेळापत्रक, अहवाल, साठा.
- **📦 GHM Stock Management**: Added stock tab with Excel upload/download functionality. Uses generic `/api/stock/GHM` and `/api/stock/GHM/upload` API routes with direct SQL queries for cross-db compatibility.
- **🔧 Stock API Fix**: Fixed SQLAlchemy session conflict by using direct SQL queries instead of model imports. Corrected table name from `stock_item` to `stock_items`.

**November 14, 2025:**
- **📱 SMS Sheet Complete Overhaul**: SMS Sheet system now matches Progress Card data exactly for all classes (1st-12th). Removed Subject Management dependency - subjects auto-detected from actual marks data.
- **🔥 Intelligent Subject Combination (9th-12th)**: SMS sheets automatically combine subjects matching Progress Card logic:
  - गणित भाग १ + गणित भाग २ = गणित (supports both Marathi देवनागरी १,२ and English 1,2 numerals)
  - विज्ञान भाग १ + विज्ञान भाग २ = विज्ञान  
  - इतिहास + भूगोल = सा. शास्त्र
  - V 3 (subject) लेखी + प्रात्याक्षिक = V 3 (subject) - vocational subjects combined
- **📊 Exam Type Support**: All exam types supported with correct tables and logic:
  - प्रथम सत्र: AkarikSankalitMarks (1st-8th) or FirstTermMarks (9th-12th) with subject combination
  - द्वितीय सत्र: SecondTermMarks (9th-12th) with same combination logic
  - घटक चाचणी: GhatakMarks (unchanged, as-is marks)
- **✅ Percentage Calculation Fix**: Fixed percentage calculation to use 100 marks per subject (was incorrectly using 20). Now shows accurate percentages in SMS sheets.
- **🎯 Universal Coverage**: Works for all classes 1st-12th (A-F divisions), HSC_VOCATIONAL, and all exam types. Pass/fail criteria: 35% minimum (consistent across 5th-10th).

**November 12, 2025:**
- **🏆 Best 3 Students Table**: Added "वर्गातील उत्तम ३ विद्यार्थी" table to प्रथम सत्र and द्वितीय सत्र full class reports. Automatically calculates and displays top 3 students (प्रथम, द्वितीय, तृतीय) with subject-wise marks, total marks, and percentage.
- **📊 पूर्ण वर्गाचा गोषवारा (Comprehensive Statistics)**: Added detailed statistics report with subject-wise breakdown (Total Students, Appeared, Pass, Fail, Percentage, Absent), overall class statistics, and colorful bar chart visualization. School name appears only once in main report header, not repeated in गोषवारा section. **All subjects visible in bar chart** - bar heights proportional to percentage (max 250px) with minimum 40px for 0% subjects to ensure all 9 subjects are visible.
- **✍️ Signature Section Repositioning**: Signature section now appears AFTER गोषवारा for better report flow. Includes designated spaces for वर्ग शिक्षक, पर्यवेक्षक, and मुख्याध्यापक.
- **📊 Report Structure**: Final order is Main marks table → Statistics section → Best 3 Students table → पूर्ण वर्गाचा गोषवारा (Statistics Report with Bar Chart) → Signature section. Works universally for all 1st-12th classes and divisions (A-F). Each teacher sees their own class report automatically - no dropdown selection needed.
- **🔗 Intelligent Data Linking with Auto-Combination**: "पूर्ण वर्गाचा अहवाल" automatically fetches marks with intelligent subject combination. For 1st-8th: uses Progress Card (AkarikSankalitMarks) which already has combined subjects. For 9th-12th: uses गुण भरा (FirstTermMarks/SecondTermMarks) with **automatic combination logic** - गणित भाग १+२ → गणित, विज्ञान भाग १+२ → विज्ञान, इतिहास+भूगोल → समाज शास्त्र. No manual configuration needed.
- **📚 Auto-Subject Detection**: System automatically detects all subjects from marks data - no need to configure subjects in Subject Management. All subjects with marks automatically appear in reports.

## Overview
This project is a comprehensive fee management system for educational institutions, specifically designed for संस्कृति संवर्धन मंडळ (Cultural Development Association). Its primary purpose is to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. Key capabilities include support for multiple fee types and payment modes, localized features like dual receipt printing and Marathi language support, and comprehensive academic reporting including detailed class statistics and progress cards. The business vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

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
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting (including detailed class statistics and progress cards), Settings, Demand & Purchase, Stock, Alumni, Teacher, Meeting, Social Media.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, multi-departmental support, and dynamic department activation/deactivation. Includes intelligent marks preservation, percentage calculation with user-defined total marks, smart reactivation of soft-deleted subjects, and automatic best student and comprehensive class statistics generation.
- **Design Patterns**: Separation of Concerns, with organizational website, fee system, and student report system integrated.
- **Automatic Backup System**: Complete automatic backup solution with change detection, background processing (every 2 hours), comprehensive coverage (database, files, configurations), and ZIP archival.
- **SMS Sheet Generation**: Dual-route architecture with consistent subject ordering from Subject Management configuration with intelligent fallback ordering.

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design, complemented by specific departmental themes.
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, professional visual styling. UI stability and preservation of tab states are prioritized. Features include business card authentication systems, compact admin login boxes, live date-time display with Marathi format, and color-coded badges for grades. Professional signature sections are integrated into reports.
- **Key Functionality**: Direct links to "आहवाल केंद्र" and "गुण नोंदणी" on the main dashboard. Bulk student deletion with checkboxes and tab-specific isolation. Comprehensive bulk and selective PDF download functionality with progress tracking. Support for full educational spectrum (1st-12th, A-F divisions + HSC_VOCATIONAL, BBA, COLLAGE/Arts streams).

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