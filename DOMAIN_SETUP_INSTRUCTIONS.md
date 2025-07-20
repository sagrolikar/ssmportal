# SSM Portal Domain Setup Guide

## Target Domain: www.ssmportal.net
## Current System: SSM Management System

---

## DNS Configuration Required

### Step 1: Access Your Domain Provider
Log into the website where you purchased `ssmportal.net`

### Step 2: DNS Management
Find "DNS Management" or "DNS Settings" section

### Step 3: Add These Records

#### A Record (Main Domain)
```
Name: @
Type: A
Value: 35.214.83.156
TTL: 3600
```

#### CNAME Record (WWW Subdomain)
```
Name: www
Type: CNAME  
Value: sanskruti-educational-system-martandmayank12.replit.app
TTL: 3600
```

#### Alternative: A Record for WWW
```
Name: www
Type: A
Value: 35.214.83.156
TTL: 3600
```

---

## Timeline
- Setup Time: 5-10 minutes
- DNS Propagation: 2-24 hours
- SSL Certificate: Automatic (via Replit)

## After Setup Complete
Your SSM Management System will be accessible at:
- https://ssmportal.net
- https://www.ssmportal.net

## Current Access
- https://sanskruti-educational-system-martandmayank12.replit.app

## Verification
After 24 hours, test:
```bash
ping ssmportal.net
ping www.ssmportal.net
```

Both should resolve to: 35.214.83.156

---

## Support
- Domain Provider: Contact your registrar support
- Replit Support: support@replit.com
- SSM System Status: All departments operational

## Complete System Features
- 9 Departments (ADMIN, SCSHS, SCSSV, JBS, MES, SANTHA, KVK, UDYAMITA, TCS)
- Alumni Management with QR Registration
- Fee Management System
- Student Report System
- Social Media Management
- Stock & Purchase Management
- Bilingual Interface (Marathi + English)