# Fee Management System - Replit Documentation

## Overview
This project is a comprehensive fee management system for educational institutions, specifically designed for संस्कृती संवर्धन मंडळ (Cultural Development Association). Its main purpose is to streamline student management, fee collection, receipt generation, and reporting processes. The system aims to provide a robust and user-friendly platform to manage various educational and organizational activities, including agricultural science, entrepreneurship development, and skills training, contributing to the broader vision of social development.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).
IMPORTANT: Domain Configuration - User has purchased ssmportal.net domain and it's WORKING PERFECTLY. Primary access via:
- https://ssmportal.net (CONFIRMED WORKING by user)
- ssmportal.net (working)
- www.ssmportal.net (not configured - shows "can't be reached")
Backup URL: https://sanskruti-educational-system-martandmayank12.replit.app

## System Architecture

### Backend Architecture
- **Framework**: Flask with SQLAlchemy ORM
- **Database**: SQLite (with PostgreSQL support configured via Drizzle ORM)
- **Authentication**: Flask-Login for session management
- **File Processing**: openpyxl and pandas for Excel operations
- **PDF Generation**: WeasyPrint for receipt printing
- **SMS Integration**: Twilio for receipt notifications

### Frontend Architecture
- **UI Framework**: Bootstrap 5.3.0 with custom CSS
- **Icons**: Font Awesome 6.0
- **Fonts**: Google Fonts (Noto Sans Devanagari for Marathi text)
- **JavaScript**: Vanilla JS with modular organization
- **Theme**: Indian tricolor-inspired design (#FF9933, #FFFFFF, #138808)

### Core System Features
- **Student Management**: Registration, data management, Excel import/export, class/division organization.
- **Fee Collection**: Support for multiple fee types (Regular, Package), payment tracking, receipt generation for various modes (Cash, Online, Bank Transfer).
- **Receipt Management**: Dual receipt printing (side-by-side A4 optimized layouts) with print-friendly styling.
- **Reporting Module**: Monthly collection, class-wise, and fee type analysis reports with Excel export.
- **Settings Management**: Configuration for school information, fee types, and user accounts.
- **Multi-user Support**: Admin (full access) and Counter users (role-based access control for fee collection).
- **Localization**: Marathi language support throughout the interface.
- **Organizational Structure**: Tab-based system for various departments (e.g., SCSHS, JBS, SCSSV, MES, TCS, KVK, UTKARSH, NIDHI, VEDA, SANTHA, ADMIN) with role-based access.
- **Integrated Management Systems**:
    - **KVK Nursery Billing**: Specialized tabs for nursery, tractor/equipment, and drone/material rental, with product management, price settings, and Excel export.
    - **Educational Department Coordination**: Topic submission interface with API integration and real-time database display.
    - **Homepage Organization**: Tab-based structure for business and educational departments.
    - **Environment and Rural Development**: Modules for land/water conservation, afforestation, agricultural development, and community organization.
    - **Utkarsh Agro Food Processing**: Modules for food processing, canteen management with SMS notifications, and product selling.
    - **Vedayan Science Center**: Student registration, equipment management, and visitor management for science education.
    - **Fund Collection (NIDHI)**: For donor and proposal management.
    - **Library Management**: Book management, issue/return system, and statistics.
    - **Alumni Management**: Batch-wise filtering, CSV download, bulk SMS, and reunion event creation, including QR code self-registration.
    - **Purchase & Demand Management**: Centralized purchase committee (SANTHA) overseeing department-wise demands, procurement, and stock distribution.
    - **Warehouse Stock Management**: Department-wise stock availability tracking with batch distribution history.
    - **Hostel Student Stock Management (SCSSV)**: Excel-based student data upload, stock entry for hostel items, and distribution tracking.
    - **Skills Development (SCSHS)**: After-school skills programs management with enrollment, fee tracking, attendance, and certification.
    - **Social Media Management (SCSHS)**: Content submission for various activities with admin review.
    - **Teacher Login Management (SCSHS)**: Class-based access control for student report system.
    - **TCS Department**: Full English interface with focus on innovation-based education.
- **System Design Decisions**:
    - **Separation of Concerns**: Organizational website, fee management, and student report systems designed as separate but integrable applications.
    - **Unified Architecture**: All systems integrated into a single-server architecture, accessible through department-specific routes.
    - **Data Persistence**: Migration from SQLite to PostgreSQL for cloud deployment.
    - **Offline Capability**: Provision for standalone, offline packages with SQLite databases.
    - **Performance**: Cache busting techniques implemented for immediate template changes.

## External Dependencies

### Python Packages
- Flask 3.0.3 (Web framework)
- Flask-SQLAlchemy 3.1.1 (Database ORM)
- Flask-Login 0.6.3 (Authentication)
- openpyxl 3.1.5 (Excel processing)
- pandas 2.2.2 (Data manipulation)
- WeasyPrint 62.3 (PDF generation)
- Twilio 9.2.4 (SMS notifications)
- Gunicorn 23.0.0 (Production server)

### Frontend Libraries
- Bootstrap 5.3.0 (UI framework)
- Font Awesome 6.0 (Icons)
- Google Fonts (Typography)

### Database Integration
- SQLite (default development database)
- PostgreSQL (production database)
- Drizzle ORM (compatibility layer)
```