# Fee Management System - Replit Documentation

## Overview
This is a comprehensive fee management system for educational institutions, specifically designed for संस्कृती संवर्धन मंडळ (Cultural Development Association). The project aims to provide a robust, multi-user system for student management, fee collection, receipt generation, and reporting. It supports multiple fee types and payment modes, with a strong emphasis on localized features like dual receipt printing and Marathi language support. The system's vision is to streamline administrative tasks for educational bodies and centralize various organizational management aspects, including academic, financial, and administrative operations, contributing to efficient organizational growth and social development initiatives.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
URGENT ISSUE (Aug 6, 2025): User experiencing frustration with persistent tab layout issues. Tabs appearing on one side, content disappearing. User expressed: "ase vhyche ek navin suru jhale one side sarv tab mala atta kantala ala yar tech tech karun" (tabs keep appearing on one side, getting annoyed by same repeating issues). Need to focus on core stability instead of repeated UI fixes.

**CRITICAL USER FEEDBACK (Aug 6, 2025):** User clearly stated "are yar tumhi nvin ka karta darveli old cantent restor karnyacha prytna karat ja ani sangitlya shivy navin ka karta" and "are baba kase kalnar he problem kadhi suru jhala te konta roolback ghenar , pudhe pudhe kam karat jato anhi tumhi kuthlytari vibhgache cantent change karun takta kase kalnar" - meaning user wants to restore old content and is frustrated with continuous content changes. **STOP ALL UI/CONTENT MODIFICATIONS IMMEDIATELY.**

## Recent Progress (Aug 6, 2025)
- **✅ CRITICAL FIX COMPLETED** - Educational department cards now open directly to dashboards
- **Direct dashboard access implemented** - SCSHS, BBA, TCS, SCSSV, JBS, MES cards bypass login and go straight to department dashboards
- **Template routing fixed** - Educational cards use specific dashboard routes (`/scshs-dashboard`, `/bba-dashboard`, `/tcs-dashboard`, `/scssv-dashboard`, `/jbs-dashboard`, `/mes-dashboard`)
- **Server errors resolved** - Added missing `role` attribute to TempUser objects preventing Internal Server Error
- **Logout behavior fixed** - All logout buttons now redirect to main portal instead of staying in department frames
- **SCSSV वस्तिगृह tab issues** - Multiple attempts to fix content visibility and tab navigation (Aug 6, 2025)
- **PERSISTENT ISSUE** - Tab layout continues to appear on one side, user frustrated with repeated same problems
- **USER FEEDBACK** - Experiencing "कंटाळा" (frustration) with recurring layout issues, requests to stop repeated fixes
- Authentication system completely implemented with professional tricolor gradient design
- All department credentials working: accounts (acc123), admin (admin123), stock (stock123), library (lib123), izest (izest123), skills (skill123), social media (social123)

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