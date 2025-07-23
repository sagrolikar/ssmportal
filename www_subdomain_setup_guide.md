# www.ssmportal.net Subdomain Setup Guide

## Current Status
- ✅ ssmportal.net is working (points to Replit)
- ❌ www.ssmportal.net needs configuration

## DNS Records Required

### Method 1: CNAME Record (Recommended)
Add this DNS record in your domain registrar's control panel:

```
Type: CNAME
Name: www
Value: sanskruti-educational-system-martandmayank12.replit.app
TTL: 300 (or minimum available)
```

### Method 2: A Record (Alternative)
If CNAME doesn't work, use A record:
```
Type: A
Name: www
Value: 35.214.83.156 (Replit's IP)
TTL: 300
```

## Setup Steps

1. **Login to your domain registrar** (where you purchased ssmportal.net)
   - GoDaddy, Namecheap, Name.com, etc.

2. **Find DNS Management** section
   - Look for "DNS", "DNS Management", or "Nameservers"

3. **Add the CNAME record:**
   - Type: CNAME
   - Host/Name: www
   - Points to: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: 300 seconds

4. **Save changes**

5. **Wait for propagation** (5 minutes to 2 hours)

6. **Test:** Open www.ssmportal.net in browser

## Verification
After setup, both URLs should work:
- ✅ https://ssmportal.net (already working)
- ✅ https://www.ssmportal.net (after DNS setup)

## Common Registrars Instructions

### GoDaddy:
1. Go to Domain Manager
2. Click DNS for your domain
3. Add Record → CNAME
4. Host: www, Points to: sanskruti-educational-system-martandmayank12.replit.app

### Namecheap:
1. Domain List → Manage
2. Advanced DNS tab
3. Add Record → CNAME
4. Host: www, Value: sanskruti-educational-system-martandmayank12.replit.app

### Name.com:
1. Domain Manager
2. DNS Records
3. Add Record → CNAME
4. Hostname: www, Target: sanskruti-educational-system-martandmayank12.replit.app

## Troubleshooting
- DNS changes can take up to 48 hours to propagate
- Clear browser cache if testing immediately
- Use online DNS checkers to verify propagation