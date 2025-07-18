# School Schedule Management System

## Overview

This is a full-stack web application for managing teacher schedules and work hour distribution in Shri Chhatrapati Shivaji High School. The system helps administrators track teachers on leave, redistribute their teaching hours among available teachers, and manage assessments. It features a modern React frontend with a Node.js/Express backend and includes specific demo teachers: श्रीराम शिरगिरे, श्री पोषट्टी यलमलवार, श्रीनिवास आंबटवार, मेहकर, सो सारिका (on leave), श्री दीपक सोनकांबळे, श्री अंजली जोशी, श्रीगोविंद रामगिरीवार, श्री गंगाधर दुबकलोड, श्री मनोहर भंडारे, श्री लक्ष्मीकांत कांजाळकर, श्री नागोराव माचापुरे, श्री प्रभाकर गुंडपवार, श्री मालू वानोळे, श्री अशोक फुलेवार, श्री साईनाथ जोरगेलवार, श्री दीपक ठाकूर, श्री महेंद्र विश्वब्रह्म, श्री रविंद्र फपागिरे, श्री धनंजय वकील, and उपमुख्याध्यापक श्री संभाजी विभुते who handles leave administration.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite for fast development and optimized production builds
- **UI Framework**: Shadcn/UI components built on Radix UI primitives
- **Styling**: Tailwind CSS with custom CSS variables for theming
- **State Management**: TanStack Query (React Query) for server state management
- **Routing**: Wouter for lightweight client-side routing
- **Form Handling**: React Hook Form with Zod validation

### Backend Architecture
- **Runtime**: Node.js with Express.js framework
- **Language**: TypeScript with ESM modules
- **API Design**: RESTful API endpoints
- **Development**: Hot reload with tsx for TypeScript execution
- **Production**: Compiled to JavaScript with esbuild

### Data Storage
- **Database**: PostgreSQL (configured for Neon Database)
- **ORM**: Drizzle ORM for type-safe database operations
- **Schema Management**: Drizzle Kit for migrations
- **Connection**: @neondatabase/serverless for serverless PostgreSQL connections

## Key Components

### Database Schema
The system uses three main entities:
1. **Teachers**: Store teacher information including name, subject, daily hours, current hours, leave status, and presence
2. **Schedule Assignments**: Track hour redistributions with teacher assignments, original teacher info, date, and subject
3. **Assessments**: Manage assessment assignments to teachers with title, subject, and grade information

### API Endpoints
- `GET /api/teachers` - Retrieve all teachers
- `GET /api/teachers/on-leave` - Get teachers currently on leave
- `GET /api/teachers/available` - Get teachers with less than 4 hours (available for extra work)
- `POST /api/schedule/generate` - Generate and redistribute teaching hours

### Frontend Components
- **Dashboard**: Main interface combining teacher management and schedule preview
- **Teacher Management Panel**: Interface for selecting teachers on leave and generating schedules
- **Schedule Preview Panel**: Real-time preview of hour redistributions and assessment assignments
- **Loading Overlay**: User feedback during schedule generation

## Data Flow

1. **Teacher Status Management**: System tracks which teachers are present, on leave, or available for additional hours
2. **Schedule Generation**: When teachers go on leave, their hours are automatically redistributed among available teachers
3. **Real-time Updates**: UI updates immediately after schedule generation using React Query invalidation
4. **Assessment Assignment**: System can assign assessments to teachers as part of the redistribution process

## External Dependencies

### Database
- **Neon Database**: Serverless PostgreSQL hosting
- **Connection Management**: Uses connection pooling for efficient database access

### UI Components
- **Radix UI**: Provides accessible, unstyled UI primitives
- **Lucide React**: Icon library for consistent iconography
- **Tailwind CSS**: Utility-first CSS framework for styling

### Development Tools
- **Replit Integration**: Configured for Replit development environment with cartographer plugin
- **Error Handling**: Runtime error overlay for development debugging

## Deployment Strategy

### Development
- Frontend served by Vite dev server with HMR
- Backend runs with tsx for TypeScript execution
- Proxy setup between frontend and backend during development

### Production
- Frontend built as static assets and served by Express
- Backend compiled to JavaScript for production deployment
- Database migrations managed through Drizzle Kit
- Environment variables for database connection and configuration

### Architecture Decisions

**Monorepo Structure**: Frontend, backend, and shared types in single repository for easier development and type sharing.

**Drizzle ORM Choice**: Selected for excellent TypeScript support and type-safe database operations without complex abstractions.

**TanStack Query**: Chosen for powerful server state management, caching, and real-time UI updates.

**Shadcn/UI**: Provides consistent, accessible components while maintaining design flexibility.

**Serverless Database**: Neon PostgreSQL chosen for scalability and reduced infrastructure management overhead.