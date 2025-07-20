# ssmportal.net DNS Configuration Guide
## For All Major Domain Providers

---

## DNS Records to Add
**Target Domain**: ssmportal.net → Your SSM Management System

### Required Records:
```
A Record: @ → 35.214.83.156
CNAME: www → sanskruti-educational-system-martandmayank12.replit.app
```

---

## 1. GoDaddy DNS Setup

**Steps:**
1. Login to GoDaddy.com
2. Go to "My Products" → "DNS" → "Manage"
3. Click "Add" button
4. Add A Record:
   - Type: A
   - Name: @
   - Value: 35.214.83.156
   - TTL: 600
5. Add CNAME Record:
   - Type: CNAME  
   - Name: www
   - Value: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: 600
6. Save Changes

---

## 2. Namecheap DNS Setup

**Steps:**
1. Login to Namecheap.com
2. Dashboard → "Manage" next to your domain
3. "Advanced DNS" tab
4. Click "Add New Record"
5. Add A Record:
   - Type: A Record
   - Host: @
   - Value: 35.214.83.156
   - TTL: Automatic
6. Add CNAME Record:
   - Type: CNAME Record
   - Host: www
   - Value: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: Automatic
7. Save All Changes

---

## 3. Cloudflare DNS Setup

**Steps:**
1. Login to Cloudflare.com
2. Select your domain
3. Go to "DNS" → "Records"
4. Click "Add record"
5. Add A Record:
   - Type: A
   - Name: @
   - IPv4 address: 35.214.83.156
   - Proxy status: DNS only (gray cloud)
6. Add CNAME Record:
   - Type: CNAME
   - Name: www
   - Target: sanskruti-educational-system-martandmayank12.replit.app
   - Proxy status: DNS only (gray cloud)
7. Save

---

## 4. HostGator/Bluehost DNS Setup

**Steps:**
1. Login to your hosting control panel
2. Find "DNS Zone Editor" or "DNS Management"
3. Select your domain
4. Add A Record:
   - Name: @
   - Type: A
   - Points to: 35.214.83.156
5. Add CNAME Record:
   - Name: www
   - Type: CNAME
   - Points to: sanskruti-educational-system-martandmayank12.replit.app
6. Save Changes

---

## 5. Domain.com DNS Setup

**Steps:**
1. Login to Domain.com
2. "My Account" → "Manage Domains"
3. Click domain name → "DNS & Nameservers"
4. "DNS Records" section
5. Add A Record:
   - Subdomain: (leave blank for @)
   - Record Type: A
   - IP Address: 35.214.83.156
6. Add CNAME Record:
   - Subdomain: www
   - Record Type: CNAME
   - Target Host: sanskruti-educational-system-martandmayank12.replit.app
7. Save

---

## 6. Google Domains DNS Setup

**Steps:**
1. Login to domains.google.com
2. Click your domain
3. Go to "DNS" in left menu
4. Scroll to "Custom resource records"
5. Add A Record:
   - Name: @
   - Type: A
   - TTL: 3600
   - Data: 35.214.83.156
6. Add CNAME Record:
   - Name: www
   - Type: CNAME
   - TTL: 3600
   - Data: sanskruti-educational-system-martandmayank12.replit.app
7. Add

---

## 7. 1&1 IONOS DNS Setup

**Steps:**
1. Login to IONOS control panel
2. "Domains & SSL" → Select domain
3. "DNS" settings
4. Add A Record:
   - Subdomain: (blank)
   - Type: A
   - Points to: 35.214.83.156
5. Add CNAME Record:
   - Subdomain: www
   - Type: CNAME
   - Points to: sanskruti-educational-system-martandmayank12.replit.app
6. Save

---

## General Instructions for Any Provider

1. **Login** to your domain registrar
2. **Find** "DNS Management" / "DNS Settings" / "Zone Editor"
3. **Add A Record**: @ → 35.214.83.156
4. **Add CNAME**: www → sanskruti-educational-system-martandmayank12.replit.app
5. **Save** changes
6. **Wait** 2-24 hours for propagation

---

## After Setup Complete

**Test These URLs (after 24 hours):**
- https://ssmportal.net
- https://www.ssmportal.net

**Both should show:** Your SSM Management System

**Current Working URL:**
- https://sanskruti-educational-system-martandmayank12.replit.app

---

## Troubleshooting

**If not working after 24 hours:**
1. Check DNS propagation: https://dnschecker.org
2. Verify records are correct
3. Contact domain provider support
4. Alternative: Use Cloudflare for faster DNS

**Need Help?**
Tell me your domain provider name, and I'll give specific step-by-step instructions!