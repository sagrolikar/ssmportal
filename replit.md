# Fee Management System - Replit Documentation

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
✅ BUSINESS ADMIN SYSTEM COMPLETED (Aug 11, 2025): Business card authentication system fully implemented with admin login box positioned independently (fixed position), department login modals with proper background blur, and all 7 departments (KVK, UDYAMITA, UTKARSH, NIDHI, GUESTHOUSE, VEDA, ENV) having individual authentication working properly.
🔒 USER SAVE REQUEST (Aug 11, 2025): "sav karun theva" - All current work state and progress saved and documented for future sessions.
✅ SPELLING CORRECTION COMPLETED (Aug 12, 2025): Successfully replaced all instances of "संस्कृती" with "संस्कृति" across:
- Homepage templates (organization_index.html, simple_org_dashboard.html)
- Database SANTHA department record
- organization_app.py department mappings, API responses, and Excel exports
- All organizational info sections and announcements

✅ SOCIAL MEDIA SPELLING FIX COMPLETED (Aug 12, 2025): Successfully corrected all 29 instances of "विद्या व्रत" to "विद्यावृत" in social media tabs across all departments including:
- Category filter dropdown options
- Post card titles and badges
- Modal headers and form submissions
- Department-specific social media functions (SCSSV, JBS, GUESTHOUSE, etc.)

✅ DEMAND SUBMISSION SYSTEM FIXED (Aug 12, 2025): Resolved critical authentication and field mapping issues in demand management system:
- Fixed contractor_details field parameter issue in DemandRequest model
- Removed @login_required decorator and implemented session-based authentication  
- Corrected department name spelling from "संस्कृती संवर्धन मंडळ - संथा" to "संस्कृति संवर्धन मंडळ - संस्था"
- Added comprehensive error logging and debugging
- System now successfully accepts and saves demand requests from all departments to SANTHA purchase committee

✅ SCHOOL REPORTS EXCEL INTEGRATION COMPLETED (Aug 13, 2025): Successfully integrated uploaded Excel student data across all school report functions:
- Fixed Excel Upload route authentication (removed organizational @login_required, implemented teacher session authentication)
- Excel Upload now stays within School Reports system instead of redirecting to organizational website
- Integrated uploaded student data loading in both Students page (/school-reports/students) and Result Entry (/school-reports/result-entry)
- Fixed header row processing issue - system now properly skips Excel headers and processes actual student data
- Teacher dhanjay can now upload 6th class Excel data and access it across all school functions
- System loads 59+ uploaded students successfully, with proper fallback to demo data if no uploads available
- Class-based filtering maintained - teachers only see their assigned class data
- Comprehensive debugging implemented to track data loading process

✅ SCSSV DEPARTMENT NAME UPDATE COMPLETED (Aug 14, 2025): Successfully updated SCSSV department name from "श्री छत्रपति शाहू सैनिक विद्यालय" to "राजश्री श्री छत्रपति शाहू सैनिक विद्यालय":
- Updated org_departments database table with new marathi_name
- Modified all department mapping functions in organization_app.py
- Updated department_name properties in models.py for DemandRequest and PurchaseOrder classes
- Updated fallback department lists and FakeDept definitions
- Added notification entry in change_logs table for tracking
- Maintained strict department isolation - no other department content affected
- Debug logs confirm new name displays correctly: "SCSSV: राजश्री श्री छत्रपति शाहू सैनिक विद्यालय"

🔒 USER SAVE REQUEST (Aug 14, 2025): "Save kara sarv" - All current work state including SCSSV department name changes saved and documented for future sessions.
🚀 SYSTEM NOW LIVE (Aug 14, 2025): "atta hi site user la vapryala suru hot ahe" - Website is now actively being used by real users. All future updates must maintain system stability and existing functionality. User feedback-based improvements should not disrupt current tab settings or content accessibility.
⚡ PERFORMANCE OPTIMIZATION IMPLEMENTED (Aug 14, 2025): "data jast store hot jail tyamule site slove chalne hang hone ase hou naye" - Database performance optimized with indexes, cleanup scripts, and monitoring tools to prevent site slowdown as data grows. Automated maintenance scripts created for ongoing performance.
🔍 DEPARTMENT ISOLATION VERIFIED (Aug 14, 2025): "he kal shikshan vibhgat student report madhe techer login edit ase tab kele hote tyamule itar tab madhe changes jhale" - Verified that teacher login edit changes were isolated to educational departments (SCSHS, SCSSV, JBS, TCS, MES) only. Other organizational departments (SANTHA, ADMIN, KVK, etc.) remain unaffected. Department isolation working properly.
🔔 CHANGE NOTIFICATION SYSTEM IMPLEMENTED (Aug 14, 2025): "atta ek kam kara kahi navin cheges kele tar main mukhprustavar ek popup notification yava" - Added comprehensive change tracking system with ChangeLog model, API endpoints (/api/get-recent-changes, /api/mark-changes-read), popup notification modal, and real-time badge on homepage. Notifications show department-wise changes with Marathi descriptions. Auto-popup disabled per user preference - notifications only show on button click.
🖼️ LOGO DISPLAY FIXED (Aug 14, 2025): "atta mukhprustavar right side cha logo chya jagi tethil white box" - Fixed image permissions and added fallback display for main_logo.jpg with error handling to prevent white box display in header. Later moved SANSKRUTI SANVARDHAN MANDAL white box to left side as per user preference shown in image.
📋 HEADER LAYOUT FINALIZED (Aug 14, 2025): "save kara" - Completed header layout with exact styling as per user's provided image. Final layout: Left side has Baba logo, center has main title "संस्कृति संवर्धन मंडळ", right side has professional white box with circular logo and "SANSKRUTI SANVARDHAN MANDAL" text matching user's design specification.
🔔 NOTIFICATION BUTTON IMPLEMENTED (Aug 14, 2025): "mukhprutsavar badal navacha yello clloure button hota disat nahi to" - Added yellow notification button with "New Changes" text on right side of header. Implemented complete notification system with modal, JavaScript functions, API endpoints integration, and department-wise change tracking.
🖼️ PROFESSIONAL LOGO INTEGRATION (Aug 14, 2025): "right side la white box kadun img last number 5278 he taka" - Replaced white box with professional SSM logo image. Properly sized and positioned logo within header boundaries using flexbox layout for optimal display.
🔧 HEADER POSITIONING OPTIMIZED (Aug 14, 2025): "ok save kara sarv" - Finalized header layout with notification button and professional logo properly positioned within header container. All UI elements now display correctly within designated areas.

🕐 LIVE DATE-TIME DISPLAY IMPLEMENTED (Aug 14, 2025): "मुखपृष्ठावर वरच्या बाजूला आजची डेट वार आणि टाईम एका कोपऱ्याला एका चौकोनी बॉक्स मध्ये लाईव्ह नेहमी चालू राहावे" - Added professional live date-time display box in top-left corner:
- Compact digital clock design with dark gradient background (grey to dark grey)
- Improved contrast with white text and yellow "LIVE CLOCK" label
- Date display in compact Marathi format: दिवस तारीख महिना वर्ष (e.g., "गुरू 14 ऑग 2025")
- Time display in digital format with monospace font and text-shadow for clarity
- Real-time updates every second using JavaScript setInterval
- Position fixed in top-left corner with proper z-index layering
- Logo repositioned to avoid overlap with live clock display
- White border and shadow for professional appearance

🔒 USER SAVE REQUEST (Aug 14, 2025): "Save kara Good night" - All current work state including live digital clock implementation with improved visibility and positioning saved and documented for future sessions.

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
- **UI/UX Decisions**: Emphasis on an intuitive Marathi interface, clean layout, responsive design, consistent branding, and professional visual styling with gradient effects and organized tab structures. UI stability and preservation of tab states across sessions are prioritized. Business card authentication systems and compact admin login boxes are implemented.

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
- Custom internal APIs for data submission and retrieval (e.g., /api/submit-coordination-topic, /api/upload-timetable-excel, /api/submit-social-media)
- External Student Report System (integrated via internal routing)

### Domain Configuration
- Primary access via: https://ssmportal.net
- Backup URL: https://sanskruti-educational-system-martandmayank12.replit.app