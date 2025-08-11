# Fee Management System - Replit Documentation

## Overview
This is a comprehensive fee management system for educational institutions, specifically designed for संस्कृती संवर्धन मंडळ (Cultural Development Association). The project aims to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. It supports multiple fee types and payment modes, with a strong emphasis on localized features like dual receipt printing and Marathi language support. The system's vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
CRITICAL: Purchase logout should NOT redirect to main page - user preference "nahi logout kelyavar mukhypage var jat ahe , tyachi garja nahi mukhypage sathi apan alredy button thevle ahe" (no need to go to main page after logout, we already have button for main page). System should stay in SANTHA dashboard and activate Admin tab.
✅ RESOLVED: SCSSV वस्तिगृह tab flash issue completely fixed - user confirmed "yes jhale" (it's working).
✅ RESOLVED: Hostel exclusive mode completely implemented and working - user confirmed "ok sarv sarv kara atta" (everything working now).
🔒 SYSTEM STATE SAVED: User instruction "ok save kara yevdhe" - All current functionality preserved and documented.

## Recent Progress (Aug 11, 2025 - Latest)
- **✅ BUSINESS CARD AUTHENTICATION SYSTEM COMPLETE** - All 7 departments now have individual login forms with password authentication
- **✅ BUSINESS ADMIN LOGIN BOX POSITIONED** - Fixed at top-right corner (-45px top, 20px right) for proper visibility
- **✅ DEPARTMENT LOGIN MODALS IMPLEMENTED** - Beautiful gradient modals with department-specific colors and icons
- **✅ PASSWORD VALIDATION WORKING** - Each department uses stored passwords from sessionStorage with defaults
- **✅ DEPARTMENT ACTIVATION CONTROL** - Admin can enable/disable departments dynamically
- **✅ ALL BUSINESS DEPARTMENTS FUNCTIONAL** - KVK, UDYAMITA, UTKARSH, NIDHI, GUESTHOUSE, VEDA, ENV all have login systems

## Previous Progress (Aug 11, 2025)
- **✅ ADMIN TAB LOGIN SYSTEM COMPLETE** - Compact login box (150px) fixed inside Admin Control Center frame header
- **✅ TAB DEACTIVATION SYSTEM WORKING** - Inactive tabs completely inaccessible with display:none and pointer-events:none
- **✅ PASSWORD MANAGEMENT FUNCTIONAL** - Admin can change passwords and they persist across sessions
- **✅ STATUS PERSISTENCE IMPLEMENTED** - Tab active/inactive states saved in sessionStorage
- **✅ ADMIN PANEL FEATURES** - Department password table, tab activation switches, real-time updates
- **✅ ADMIN TAB COMPLETELY IMPLEMENTED** - Beautiful colorful design with golden crown icons, comprehensive content
- **✅ DEFAULT ADMIN TAB SYSTEM** - Admin tab automatically active when SANTHA loads, set as primary landing page
- **✅ PURCHASE LOGOUT → ADMIN TAB REDIRECT** - Fixed logout to stay in SANTHA dashboard and activate Admin tab (no main page redirect)
- **✅ SMART TAB MANAGEMENT** - Admin tab hides during purchase committee access, automatically restores after logout
- **✅ COMPREHENSIVE ADMIN CONTENT** - सर्व घोषणा, maintenance schedule, system status, site usage guidelines
- **✅ URL PARAMETER SUPPORT** - `?tab=admin` automatically activates Admin tab, clean URL management
- **✅ INTELLIGENT DETECTION** - Session-based purchase logout detection with automatic Admin tab activation
- **✅ CRITICAL LOGOUT FUNCTIONS FIXED** - Created missing `santhaPurchaseLogout()` and `santhaLogout()` functions
- **✅ PURCHASE TAB LOGOUT WORKING** - Complete content clearing and redirect system implemented  
- **✅ SANTHA DEPARTMENT LOGOUT** - All SANTHA tabs now have working logout with proper session cleanup
- **✅ DIRECT ACCESS PREVENTION** - Backend controls prevent re-access after logout
- **✅ VISUAL FEEDBACK SYSTEM** - Clear loading indicators during logout process
- **✅ FORCE LOGOUT SYSTEM IMPLEMENTED** - Instant tricolor loading screen with immediate content clearing
- **✅ माझी विद्यार्थी TAB PERMANENTLY REMOVED** - Completely removed from SANTHA navigation area as requested
- **✅ COMPREHENSIVE NAVIGATION FIXES IMPLEMENTED** - Complete overhaul of tab navigation system
- **✅ INACTIVE TABS ACTIVATED** - बांधकाम (construction) and all other department tabs now active
- **✅ WRONG CONTENT REMOVAL** - माझी विद्यार्थी content removed from purchase tab (now external link)
- **✅ Health Department Authentication** - Beautiful red gradient modal with health123 password
- **✅ Global Logout System** - Master logout button for all departments with comprehensive session cleanup
- **✅ Tab State Preservation** - Advanced session storage based state management prevents navigation issues
- **✅ Purchase Committee Management** - Fixed all demand management navigation and logout problems
- **✅ Error Handling Enhanced** - Comprehensive error catching and recovery for tab navigation
- **✅ User Issues Resolved** - All 4 reported problems systematically addressed and fixed

### Previous Achievements (Aug 10, 2025)
- **✅ SCSSV HOSTEL EXCLUSIVE MODE COMPLETELY FIXED** - Full exclusive mode system working perfectly
- **✅ Beautiful Blue Gradient Modal IMPLEMENTED** - Professional hostel authentication modal matching admin/stock pattern
- **✅ Hostel Sub-tabs Preservation System WORKING** - Both "मुख्य व्यवस्थापन" and "साहित्य वितरण" tabs preserved during exclusive mode

### Previous Critical Fixes (Aug 9, 2025)
- **✅ CRITICAL FIX COMPLETED** - Educational department cards now open directly to dashboards
- **✅ SCSSV वस्तिगृह Flash Issue FIXED** - Tab content no longer flashes and disappears when clicked
- **✅ SCSSV वस्तिगृह Authentication System COMPLETED** - Full hostel management login system working perfectly
- **Direct dashboard access implemented** - All educational departments (SCSHS, BBA, TCS, SCSSV, JBS, MES) bypass login and go straight to dashboards
- **Template routing fixed** - Educational cards use specific dashboard routes with direct access
- **Custom tab switching implemented** - SCSSV hostel management uses custom `switchHostelTab()` function to prevent Bootstrap animation interference
- **Server errors resolved** - Added missing `role` attribute to TempUser objects preventing Internal Server Error
- **User requirement satisfied** - Main portal educational cards provide direct access as requested
- **Logout behavior confirmed** - Users return to main portal after logout where all departments are visible
- **Console logging verified** - Dashboard loading success confirmed with proper department context setting
- **Duplicate modal issue RESOLVED** - Fixed duplicate login frames, single clean authentication modal working
- **Authentication bypass bug FIXED** - "रद्द करा" button properly returns to default शिक्षण विभाग tab
- **SANTHA Meal Management Flash FIXED** - Custom switchMealTab() function prevents tab content flash/hide in भोजन विभाग व्यवस्थापन
- **SANTHA HR Management Flash FIXED** - Custom switchHRTab() function prevents tab flash in मानव संसाधन विभाग व्यवस्थापन
- **ALL SANTHA DEPARTMENT TABS WORKING** - Both meal management and HR management tabs switching smoothly without flash issues
- **SANTHA DIRECT ACCESS IMPLEMENTED** - /dashboard?dept=SANTHA bypasses main portal for instant dashboard access like educational departments
- **🚨 CONTENT VISIBILITY CRISIS IDENTIFIED** - User reported spending full day fixing tab content disappearing across departments
- **⚠️ STABILITY REQUIRED** - User instruction: "कही करू नको सगळे सेव्ह करून ठेव" (Don't do anything, save everything as is)
- **📋 TAB COUNT VERIFICATION** - System shows 79 tab-panes in template, multiple departments affected by content visibility issues
- **✅ iZest Automatic Activation IMPLEMENTED** - Force activate iZest tab after login with comprehensive DOM manipulation
- **🔄 Enhanced iZest Exclusive Mode** - Multiple hide methods, improved console logging, automatic tab switching on page load
- **🎯 First-Time Login Fix COMPLETED** - iZest tabs now hide immediately on fresh login from main portal (not only after logout-login cycle)
- **✅ STOCK AUTHENTICATION SYSTEM COMPLETED** - Beautiful password-only modal (stock123) with iZest's exact exclusive mode methodology
- **🚫 DOUBLE LOGIN FORM ISSUE FIXED** - Removed data-bs-toggle attributes from Stock tab buttons to prevent duplicate authentication prompts
- **🔒 Stock Exclusive Mode Working** - First-time login works properly using iZest's proven 50ms delay and force DOM manipulation
- **🛡️ ADMIN SAFETY SYSTEM FULLY IMPLEMENTED & TESTED** - Complete safety center with 6 functional buttons
- **✅ SAFETY BUTTONS WORKING** - All buttons visible and functional: Complete System Backup (2.9MB ZIP), System Restore, System Status, Data Export, Advanced Tools, Emergency Reset
- **✅ BACKUP SYSTEM VERIFIED** - HTTP 200 responses, routes working, templates loading, auto-backup every 5 minutes
- **🔧 TAB RECOVERY SYSTEM IMPLEMENTED** - Ultimate solution for tab inactive issues with auto-preservation every 3 seconds
- **✅ HOSTEL EXCLUSIVE MODE FIXED** - Complete exclusive mode system with proper logout functionality matching iZest behavior
- **💾 AUTO TAB PRESERVATION** - Tabs automatically preserve state, restore on page load, force activation if inactive detected
- **🔄 COMPREHENSIVE TAB RECOVERY** - Handles exclusive modes restoration, 10-second inactive tab detection, click-based preservation
- Authentication system completely implemented with professional tricolor gradient design
- All department credentials working: accounts (acc123), admin (admin123), stock (stock123), library (lib123), izest (izest123), skills (skill123), social media (social123), hostel (hostel123)
- **✅ ADMIN SAFETY FEATURES FULLY ACTIVE** - Manual backup, system status, data export, advanced tools, emergency reset
- **🔒 SYSTEM STATE PRESERVED** - User instruction: "sarv sav kara" - All current functionality saved and preserved
- **⚠️ TAB STABILITY WARNING** - User noted tabs may become inactive, system state documented for recovery

## System Architecture

### Backend
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production)
- **Authentication**: Flask-Login for session management
- **Key Modules**: Student Management, Fee Collection, Receipt Management, Reporting, Settings Management, Demand & Purchase Management, Stock Management, Alumni Management, Teacher Management, Meeting Management, Social Media Management.
- **Multi-user Support**: Admin, Counter users (Table1, Table2, Table3), Department-specific users with role-based access control.
- **Core Features**: Dual receipt printing (A4 optimized), Excel import/export (with Marathi support), SMS notifications, comprehensive reporting, school branding customization, QR code generation for alumni self-registration, class-based access control for teachers, and multi-departmental support.
- **Design Patterns**: Separation of Concerns (organizational website, fee system, student report system are separate but integrated via external links or internal routing).

### Frontend
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808), with specific departmental themes (e.g., Space theme for Vedayan Science Center).
- **UI/UX Decisions**: Emphasis on intuitive Marathi interface, clean layout, responsive design, consistent branding, professional visual styling with gradient effects and organized tab structures. UI stability is prioritized.

## External Dependencies

### Python Packages
- Flask (Web framework)
- Flask-SQLAlchemy (Database ORM)
- Flask-Login (Authentication)
- openpyxl (Excel processing)
- pandas (Data manipulation)
- WeasyPrint (PDF generation)
- Twilio (SMS notifications)
- Gunicorn (Production WSGI server)
- qrcode (QR code generation)

### Frontend Libraries
- Bootstrap 5.3.0 (UI framework)
- Font Awesome 6.0 (Icons)
- Google Fonts (Typography)

### Database Integration
- SQLite (default development database)
- PostgreSQL (production database)
- Drizzle ORM (compatibility layer)

### APIs/Services
- Twilio (for SMS notifications)
- Google Fonts (for typography)
- Custom internal APIs for data submission and retrieval (e.g., /api/submit-coordination-topic, /api/upload-timetable-excel, /api/submit-social-media)
- External Student Report System (integrated via internal routing for full self-containment)

### Domain Configuration
- Primary access via: https://ssmportal.net
- Backup URL: https://sanskruti-educational-system-martandmayank12.replit.app
```