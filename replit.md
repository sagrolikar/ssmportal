# Fee Management System - Replit Documentation

## Overview
This project is a comprehensive fee management system for educational institutions, specifically designed for संस्कृती संवर्धन मंडळ (Cultural Development Association). Its main purpose is to streamline student management, fee collection, receipt generation, and reporting processes. The system aims to provide a robust, user-friendly platform to manage financial operations efficiently for various educational and organizational departments within the association, including schools, agricultural centers, and other business units. Key capabilities include multi-fee type collection, dual receipt printing, detailed reporting, and integration with external communication channels. The business vision is to offer a centralized management solution that reduces manual effort, improves accuracy, and provides actionable insights for financial and operational decision-making.

## User Preferences
Preferred communication style: Simple, everyday language.
User feedback: Avoid creating multiple download packages repeatedly. User prefers working online system over frequent offline package downloads.
CRITICAL: Never modify existing department tabs or names without explicit user permission. User has emphasized multiple times "टॅबला धक्का लावू नका" (don't touch existing tabs). Only add new features when specifically requested.
IMPORTANT: Avoid excessive experimentation with UI changes. User prefers stability over cosmetic improvements. Focus on core functionality preservation. If UI changes don't work immediately, stop attempts to prevent system corruption. User instruction: "जास्त प्रयोग करू नका सगळे काम बिघडू शकतात" (don't do too many experiments, all work might get spoiled).
CRITICAL: If changes are not visible to user, stop UI modifications immediately and move to other functional work. User feedback: "changes mala visibel hot nahit yar yachyavar adhi kam kara bar" (changes not visible to me, work on other things first).

## System Architecture

### UI/UX Decisions
The system features a clean, intuitive interface built with Bootstrap 5.3.0 and custom CSS. It incorporates Font Awesome 6.0 for icons and Google Fonts (Noto Sans Devanagari) for typography, ensuring full Marathi language support. The design uses an Indian tricolor-inspired theme (#FF9933, #FFFFFF, #138808) for branding consistency. There is a strong emphasis on stable UI over frequent cosmetic changes, with design decisions prioritizing functionality and ease of use. Key UI elements include dual receipt printing (side-by-side A4 optimized layouts), organized tab-based navigation for various departments, and consistent styling across all modules.

### Technical Implementations
The backend is developed using Flask with SQLAlchemy ORM. It supports file processing via `openpyxl` and `pandas` for Excel operations, PDF generation using `WeasyPrint` for receipts, and SMS notifications via `Twilio`. Authentication is managed with Flask-Login. The system includes robust modules for student management (including Excel import/export), comprehensive fee collection (supporting multiple fee types and payment modes), flexible receipt generation, and detailed reporting with Excel export capabilities. Multi-user support with role-based access control (Admin, Counter users) is implemented. Advanced features include a KVK nursery billing system, educational department coordination topic submission, teacher authentication and class-based access control, social media management, alumni management with QR code registration, library management, and various departmental management systems (e.g., Utkarsh Agro, Vedayan Science Center, Fund Collection). Offline package creation ensures system portability.

### Feature Specifications
- **Student Management:** Registration, data management, Excel import/export, class/division organization.
- **Fee Collection:** Multiple fee types (Regular, Package), payment tracking, receipt generation, various payment modes (Cash, Online, Bank Transfer).
- **Receipt Management:** Dual, A4 optimized, print-friendly receipts.
- **Reporting:** Monthly collection, class-wise, fee type analysis, Excel export.
- **Settings:** School information, fee type, user account management.
- **Multi-user Support:** Admin and Counter users with role-based access.
- **Tab Authentication System:** Username/password authentication for all department tabs except "शिक्षण विभाग" (Education Department). Valid credentials: admin/admin123, user/user123, manager/manager123, staff/staff123, teacher/teacher123, coordinator/coord123. Authentication status persists in browser session.
- **Departmental Management:** Specialized dashboards and functionalities for KVK (Agricultural Science Center), Utkarsh Agro (Food Processing), Nidhi (Fund Collection), Vedayan Science Center, and other educational departments like TCS (Concept School) with dedicated features (e.g., innovation department, skills development).
- **Stock & Purchase Management:** Demand management, purchase order creation, inventory tracking for approved material distribution, and hostel student stock management.
- **Communication:** SMS notifications for receipts and daily announcements.
- **Data Persistence:** User credentials, settings, and collected data are persisted securely.

### System Design Choices
The architecture emphasizes separation of concerns, with the fee management system, organizational website, and student report system designed as modular components that can be integrated or deployed standalone. A unified single-server architecture is preferred for online deployment, with external systems integrated via API calls or internal routing rather than external URLs to ensure stability. Data consistency is maintained through proper database schema design and validation. Cache prevention mechanisms are implemented to ensure immediate visibility of updates. Localization for Marathi language is a core design principle across the entire interface.

## External Dependencies

### Python Packages
- Flask 3.0.3
- Flask-SQLAlchemy 3.1.1
- Flask-Login 0.6.3
- openpyxl 3.1.5
- pandas 2.2.2
- WeasyPrint 62.3
- Twilio 9.2.4
- Gunicorn 23.0.0

### Frontend Libraries
- Bootstrap 5.3.0
- Font Awesome 6.0
- Google Fonts

### Database Integration
- SQLite (for development and offline packages)
- PostgreSQL (for production)
- Drizzle ORM (configured for PostgreSQL support)