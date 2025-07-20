# Indian Domain Providers DNS Setup for ssmportal.net

## DNS Records Required:
```
A Record: @ → 35.214.83.156
CNAME: www → sanskruti-educational-system-martandmayank12.replit.app
```

---

## 1. BigRock DNS Setup

**Steps:**
1. Login to BigRock.in
2. "My Account" → "Manage Orders" 
3. Click "Manage" next to your domain
4. Go to "DNS Management"
5. Add A Record:
   - Host: @
   - Points To: 35.214.83.156
   - TTL: 14400
6. Add CNAME Record:
   - Host: www
   - Points To: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: 14400
7. Update

---

## 2. GoDaddy India DNS Setup

**Steps:**
1. Login to GoDaddy.com/en-in
2. "My Products" → "DNS"
3. Click "Manage" next to ssmportal.net
4. Click "Add" button
5. Add A Record:
   - Type: A
   - Name: @
   - Value: 35.214.83.156
   - TTL: 600
6. Add CNAME Record:
   - Type: CNAME
   - Name: www
   - Value: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: 600
7. Save

---

## 3. ResellerClub DNS Setup

**Steps:**
1. Login to ResellerClub panel
2. "Domains" → "Manage"
3. Search for ssmportal.net
4. Click "DNS Management"
5. Add A Record:
   - Host: @
   - Value: 35.214.83.156
6. Add CNAME Record:
   - Host: www
   - Value: sanskriti-educational-system-martandmayank12.replit.app
7. Save Changes

---

## 4. HostGator India DNS Setup

**Steps:**
1. Login to HostGator.in
2. cPanel → "Zone Editor"
3. Select ssmportal.net domain
4. "Add Record"
5. Add A Record:
   - Name: @
   - Type: A
   - Record: 35.214.83.156
6. Add CNAME Record:
   - Name: www
   - Type: CNAME
   - Record: sanskruti-educational-system-martandmayank12.replit.app
7. Add Record

---

## 5. Net4India DNS Setup

**Steps:**
1. Login to Net4.in
2. "Domain Panel"
3. Select ssmportal.net
4. "DNS Management"
5. Add A Record:
   - Subdomain: (blank for @)
   - Type: A
   - Destination: 35.214.83.156
6. Add CNAME Record:
   - Subdomain: www
   - Type: CNAME
   - Destination: sanskruti-educational-system-martandmayank12.replit.app
7. Update

---

## 6. Bluehost India DNS Setup

**Steps:**
1. Login to Bluehost.in
2. "Domains" tab
3. Find ssmportal.net → "Manage"
4. "DNS" section
5. Add A Record:
   - Host Record: @
   - Points To: 35.214.83.156
   - TTL: 14400
6. Add CNAME Record:
   - Host Record: www
   - Points To: sanskruti-educational-system-martandmayank12.replit.app
   - TTL: 14400
7. Save

---

## 7. 1&1 IONOS India DNS Setup

**Steps:**
1. Login to IONOS.in
2. "Domains & SSL"
3. Click on ssmportal.net
4. "DNS" settings
5. Add A Record:
   - Subdomain: (leave blank)
   - Type: A
   - Points to: 35.214.83.156
6. Add CNAME Record:
   - Subdomain: www
   - Type: CNAME
   - Points to: sanskruti-educational-system-martandmayank12.replit.app
7. Save

---

## Generic Steps for Any Provider:

### Step 1: Login
Access your domain provider's website and login

### Step 2: Find DNS Management
Look for: "DNS Management" / "DNS Settings" / "Zone Editor" / "Domain Settings"

### Step 3: Add A Record
- **Host/Name**: @ (or leave blank)
- **Type**: A
- **Value/Points To**: 35.214.83.156
- **TTL**: 3600 or Auto

### Step 4: Add CNAME Record  
- **Host/Name**: www
- **Type**: CNAME
- **Value/Points To**: sanskruti-educational-system-martandmayank12.replit.app
- **TTL**: 3600 or Auto

### Step 5: Save Changes
Click "Save" / "Update" / "Add Record"

### Step 6: Wait for Propagation
**Time**: 2-24 hours for worldwide DNS update

---

## After Setup Complete:

**Test URLs (after 24 hours):**
- https://ssmportal.net ← Your SSM System
- https://www.ssmportal.net ← Your SSM System

**Current Working URL:**
- https://sanskruti-educational-system-martandmayank12.replit.app

---

## Verification Commands:
```bash
# Test after 24 hours
ping ssmportal.net
ping www.ssmportal.net
# Both should show: 35.214.83.156
```

**Need specific help?** 
Tell me your exact domain provider name!