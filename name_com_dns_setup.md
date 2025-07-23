# Name.com DNS Setup for www.ssmportal.net

## Current Status (from screenshot):
- ✅ ssmportal.net → Verified and working
- ❌ www.ssmportal.net → Failed (needs DNS configuration)

## Name.com DNS Setup Steps:

### 1. Login to Name.com
- Go to name.com and login to your account

### 2. Find Your Domain
- Click on "Domain Manager" or "My Domains"
- Find ssmportal.net in your domain list

### 3. Access DNS Settings
- Click on ssmportal.net
- Look for "DNS Records" or "DNS Management" tab
- Click on it

### 4. Add CNAME Record for www
Add this exact record:

```
Record Type: CNAME
Host: www
Answer: sanskruti-educational-system-martandmayank12.replit.app
TTL: 300 (or leave default)
```

### 5. Alternative A Record (if CNAME doesn't work)
If CNAME gives error, try A record:

```
Record Type: A
Host: www  
Answer: 34.111.179.208
TTL: 300
```

### 6. Save Changes
- Click "Add Record" or "Save"
- Wait 5-30 minutes for DNS propagation

## Verification Steps:
1. Wait 10-15 minutes after adding record
2. Go back to Replit Deployment → Domains
3. Click "Verify" button next to www.ssmportal.net
4. If still failed, wait up to 2 hours and try again

## Expected Result:
After successful setup, both should show "Verified":
- ✅ ssmportal.net
- ✅ www.ssmportal.net

## Common Name.com Interface:
- Look for "DNS Records" tab in domain management
- Add new record button (usually blue "+" or "Add Record")
- Make sure to save/apply changes

## Important Notes:
- DNS changes can take 5 minutes to 2 hours
- Don't panic if verification fails initially
- Replit may take time to detect DNS changes
- Clear browser cache when testing