# Fee Management System - Replit Documentation

## Overview
This is a comprehensive fee management system for educational institutions, specifically designed for संस्कृती संवर्धन मंडळ (Cultural Development Association). The system's main purpose is to streamline student management, fee collection, receipt generation, and reporting. It aims to support various departments including educational, agricultural, and business units, providing a unified central management system. The project's ambition is to offer a robust, multi-user platform accessible online and offline, serving as a complete educational and organizational management solution for all entities under the संस्कृती संवर्धन मंडळ.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
CRITICAL: User emphasized: "he sarv changes koni sangitle hote sarv cantent gela mi ki ti vela sangu jevdhe sangitle tevdhach kara" - Only make the specific changes requested by user, avoid making additional changes that weren't asked for.
IMPORTANT: Domain Configuration - User has purchased ssmportal.net domain and it's WORKING PERFECTLY. Primary access via:
- https://ssmportal.net (CONFIRMED WORKING by user)
- ssmportal.net (working)
- www.ssmportal.net (not configured - shows "can't be reached")
Backup URL: https://sanskruti-educational-system-martandmayank12.replit.app

## System Architecture

### Core Design Principles
- **Separation of Concerns:** Distinct applications for organizational website, fee management, and student reports, integrated via external links or internal routing.
- **Role-Based Access Control:** Multi-user support with Admin, Counter, and Department-specific roles.
- **Bilingual Support:** Full Marathi language interface with English options for specific departments.
- **Offline Capability:** Provision for standalone, offline deployments with SQLite.

### Technical Implementation
- **Backend**: Flask with SQLAlchemy ORM for database interaction, Flask-Login for authentication. Utilizes `openpyxl` and `pandas` for Excel operations, `WeasyPrint` for PDF generation, and `Twilio` for SMS notifications. Gunicorn is used for production.
- **Frontend**: Bootstrap 5.3.0 for UI, Font Awesome 6.0 for icons, Google Fonts (Noto Sans Devanagari) for typography. Custom CSS and vanilla JavaScript with modular organization.
- **Database**: Primarily SQLite for development and PostgreSQL for production environments.
- **File Management**: Comprehensive Excel import/export functionality with flexible column mapping and proper encoding (UTF-8 BOM) for Marathi text.
- **PDF Generation**: WeasyPrint for dual-format (side-by-side) A4 optimized receipt printing.

### Key Features
- **Student Management**: Registration, data management, Excel import/export, class/division organization.
- **Fee Collection**: Multiple fee types (Regular, Package), payment tracking, receipt generation, multiple payment modes (Cash, Online, Bank Transfer).
- **Receipt Management**: Dual-receipt printing, A4 optimized layouts, print-friendly styling.
- **Reporting Module**: Monthly collection, class-wise, fee type analysis, and Excel export.
- **Settings Management**: School info, fee type, and user account configuration.
- **Departmental Modules**:
    - **Educational Departments**: Student reports, academic management (exam schedules, result entry, attendance), library management, timetable and teacher substitution.
    - **KVK (Agricultural Science Center)**: Seed research, farmer training, new tech adoption, quality control, agricultural festivals.
    - **Utkarsh Agro Company**: Food processing (production, stock), canteen billing (SMS notifications), product selling (sales, customer management).
    - **UDYAMITA (Entrepreneurship Development Center)**: Trainer management, batch planning, trainee hostel, food systems.
    - **SANTHA (Cultural Department)**: Centralized student management, alumni management (QR code registration, batch-wise filtering, SMS), meeting announcements, HR and vehicle management, purchase committee (demand/purchase management), warehouse stock management.
    - **Vedayan Science Center**: Student registration, equipment management, visitor management, lab booking with a space-themed UI.
    - **TCS (The Concept School)**: Innovation-based education, smart classrooms, AI-based teaching, full English interface.
- **Communication**: SMS notifications for receipts and daily announcements.
- **Branding**: Indian tricolor-inspired theme, organizational logos, and custom domain support.
- **SEO**: Comprehensive meta tags, sitemap.xml, and robots.txt configuration.

## External Dependencies

### Python Packages
- `Flask` (Web framework)
- `Flask-SQLAlchemy` (Database ORM)
- `Flask-Login` (Authentication)
- `openpyxl` (Excel processing)
- `pandas` (Data manipulation)
- `WeasyPrint` (PDF generation)
- `Twilio` (SMS notifications)
- `Gunicorn` (Production server)

### Frontend Libraries
- `Bootstrap 5.3.0` (UI framework)
- `Font Awesome 6.0` (Icons)
- `Google Fonts` (Typography)

### Database Integration
- `SQLite` (default development database)
- `PostgreSQL` (production database)
- `Drizzle ORM` (compatibility layer)