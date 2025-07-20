# Name.com DNS Setup for ssmportal.net

## ✅ Domain Provider: Name.com, Inc.
## 🎯 Target: Connect to SSM Management System

---

## Step-by-Step DNS Configuration

### Step 1: Login to Name.com
1. Go to **www.name.com**
2. Click "**Sign In**" (top-right)
3. Login with your credentials

### Step 2: Access Domain Management
1. After login, go to "**My Account**"
2. Click "**My Domains**" 
3. Find **ssmportal.net** in the list
4. Click "**Manage**" next to it

### Step 3: DNS Management
1. In domain management page, look for "**DNS Records**" tab
2. Click on "**DNS Records**" or "**Manage DNS**"
3. You'll see current DNS records

### Step 4: Add A Record
1. Click "**Add Record**" or "**+ Add**" button
2. Select record type: **A**
3. Fill details:
   - **Host**: @ (or leave blank)
   - **Answer**: 35.214.83.156
   - **TTL**: 300 (or default)
4. Click "**Add Record**"

### Step 5: Add CNAME Record
1. Click "**Add Record**" again
2. Select record type: **CNAME**
3. Fill details:
   - **Host**: www
   - **Answer**: sanskruti-educational-system-martandmayank12.replit.app
   - **TTL**: 300 (or default)
4. Click "**Add Record**"

### Step 6: Save Changes
1. Click "**Save Changes**" or "**Update**"
2. Confirm the changes

---

## Expected DNS Records After Setup:

```
Type: A
Host: @
Answer: 35.214.83.156
TTL: 300

Type: CNAME  
Host: www
Answer: sanskruti-educational-system-martandmayank12.replit.app
TTL: 300
```

---

## Timeline & Verification

### Propagation Time:
- **Name.com**: Usually 15-30 minutes
- **Global DNS**: 2-6 hours maximum
- **Full propagation**: Up to 24 hours

### Test After 2-6 Hours:
- Visit: **https://ssmportal.net**
- Visit: **https://www.ssmportal.net**
- Both should show your SSM Management System

### Current Working URL:
- https://sanskruti-educational-system-martandmayank12.replit.app

---

## Alternative Name.com Interface Steps:

### If you see different interface:
1. Login to Name.com
2. Look for "**Domain Manager**" or "**DNS Manager**"
3. Select ssmportal.net
4. Find "**Advanced DNS**" or "**Custom DNS Records**"
5. Add same A and CNAME records as above

---

## Verification Commands:

**After 6 hours, test these:**
```bash
# Check if domain resolves to correct IP
ping ssmportal.net
# Should show: 35.214.83.156

ping www.ssmportal.net  
# Should show: 35.214.83.156
```

**Online DNS Checker:**
- Visit: https://dnschecker.org
- Enter: ssmportal.net
- Check global propagation status

---

## Troubleshooting:

**If not working after 24 hours:**

1. **Double-check records:**
   - A Record: @ → 35.214.83.156
   - CNAME: www → sanskruti-educational-system-martandmayank12.replit.app

2. **Check for typos:**
   - No extra spaces
   - Correct IP address
   - Correct Replit URL

3. **Contact Support:**
   - Name.com Support: support@name.com
   - Live Chat: Available on name.com

4. **Clear DNS Cache:**
   - Windows: `ipconfig /flushdns`
   - Mac: `sudo dscacheutil -flushcache`

---

## Success Indicators:

### ✅ After Setup Complete:
- **https://ssmportal.net** → Shows SSM Management System
- **https://www.ssmportal.net** → Shows SSM Management System
- Professional domain for your organization
- All 9 departments accessible via custom domain
- Alumni management, fee system, reports - all via ssmportal.net

### 📊 Your Complete System:
```
🌐 Professional Domain: www.ssmportal.net
🏢 9 Departments: ADMIN, SCSHS, SCSSV, JBS, MES, SANTHA, KVK, UDYAMITA, TCS
👥 Alumni Management with QR Registration
💰 Complete Fee Management System
📊 Student Report & Analytics
📱 Social Media Management
📦 Stock & Purchase Management
🌍 Bilingual Interface (Marathi + English)
```

**Ready to configure? Follow the steps above!**