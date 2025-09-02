# 📧 Zoho Mail Setup Guide for info@ssmportal.net

## Step 1: Zoho Mail Account Creation

### 1.1 Visit Zoho Mail
- Go to: https://www.zoho.com/mail/
- Click **"Get Started Free"**
- Select **"Add your existing domain"**

### 1.2 Enter Domain Details
- Domain: `ssmportal.net`
- Purpose: Business
- Users: 5 (Free plan allows 5 users)

### 1.3 Admin Account Creation
- Admin Email: Will be created as admin@ssmportal.net
- Admin Name: [Your Name]
- Password: [Strong Password]
- Mobile: [Your Mobile Number]

## Step 2: Domain Verification

### Method 1: HTML File Verification (Recommended)
1. Zoho will provide an HTML file (e.g., `zohoverify.html`)
2. Upload this file to your domain root: `https://ssmportal.net/zohoverify.html`
3. Click **"Verify"** in Zoho dashboard

### Method 2: DNS TXT Record
```
Host: @
Type: TXT
Value: zoho-verification=zb********.zmverify.zoho.in
TTL: 14400
```

## Step 3: MX Records Configuration

Add these MX records to your domain DNS:

```
Priority 10: mx.zoho.in
Priority 20: mx2.zoho.in  
Priority 50: mx3.zoho.in
```

### DNS Configuration Example:
```
Type: MX
Host: @
Points to: mx.zoho.in
Priority: 10
TTL: 14400

Type: MX
Host: @
Points to: mx2.zoho.in
Priority: 20
TTL: 14400

Type: MX
Host: @
Points to: mx3.zoho.in
Priority: 50
TTL: 14400
```

## Step 4: SPF and DKIM Records (Optional but Recommended)

### SPF Record:
```
Type: TXT
Host: @
Value: v=spf1 include:zoho.in ~all
TTL: 14400
```

### DKIM Record:
```
Type: TXT
Host: zmail._domainkey
Value: [Zoho will provide this after setup]
TTL: 14400
```

## Step 5: Create Email Accounts

### Primary Accounts to Create:
1. **info@ssmportal.net** - Main contact email
2. **admin@ssmportal.net** - Administrative emails
3. **support@ssmportal.net** - Support queries
4. **noreply@ssmportal.net** - Automated emails
5. **reports@ssmportal.net** - Report notifications

### User Creation Process:
1. Go to Zoho Admin Console
2. Click **"Add User"**
3. Enter user details:
   - Email: info@ssmportal.net
   - Display Name: SSM Portal Info
   - Password: [Set strong password]

## Step 6: Email Client Configuration

### Web Access:
- URL: https://mail.zoho.in
- Username: info@ssmportal.net
- Password: [Your Password]

### Mobile App Setup:
1. Download **Zoho Mail** app
2. Add account: info@ssmportal.net
3. Enter password
4. Enable push notifications

### Outlook/Thunderbird Configuration:
```
IMAP Settings:
Server: imap.zoho.in
Port: 993
Security: SSL/TLS

SMTP Settings:
Server: smtp.zoho.in
Port: 465
Security: SSL/TLS
Authentication: Required
```

## Step 7: Professional Signature Setup

### Email Signature Template:
```
--
[Your Name]
[Your Designation]
संस्कृति संवर्धन मंडळ (Sanskruti Samvardhan Mandal)
📧 info@ssmportal.net
🌐 https://ssmportal.net
📱 [Your Phone Number]
🏫 Shri Chhatrapati Shivaji Highschool & Jr. College Sagroli
```

## Step 8: Auto-Reply Setup

### Standard Auto-Reply Message:
```
Subject: Thank you for contacting SSM Portal

Dear [Name],

Thank you for reaching out to us. We have received your message and will respond within 24 hours.

For urgent matters, please call: [Phone Number]

Best regards,
SSM Portal Team
संस्कृति संवर्धन मंडळ
```

## Step 9: Website Integration

### Update Contact Information:
- Replace all email references in website
- Update contact forms to send to info@ssmportal.net
- Configure automated notifications

### Email Templates for Notifications:
1. Fee payment confirmations
2. Student registration confirmations  
3. Report generation notifications
4. System alerts

## Step 10: Testing Checklist

- [ ] Send test email from info@ssmportal.net
- [ ] Receive test email to info@ssmportal.net
- [ ] Test auto-reply functionality
- [ ] Verify mobile app access
- [ ] Test contact form integration
- [ ] Check spam folder configuration

## Troubleshooting

### Common Issues:
1. **MX Records not propagating**: Wait 24-48 hours
2. **Emails going to spam**: Setup SPF/DKIM records
3. **Mobile app not syncing**: Check IMAP settings
4. **Domain not verified**: Double-check HTML file placement

### Support Contacts:
- Zoho Support: https://help.zoho.com/portal/en/newticket
- Domain Provider: [Your domain registrar support]

## Security Best Practices

1. **Strong Passwords**: Use 12+ characters with symbols
2. **Two-Factor Authentication**: Enable 2FA in Zoho
3. **Regular Backups**: Export important emails
4. **Access Control**: Limit admin access
5. **Monitor Activity**: Check login logs regularly

## Free Plan Limitations

- 5 users maximum
- 5GB storage per user
- Web and mobile access
- Basic spam protection
- Standard support

## Upgrade Options

### Zoho Mail Standard (₹60/user/month):
- 30GB storage per user
- Enhanced security features
- Advanced admin controls
- Priority support

---

**Setup Timeline**: 1-3 days (depending on DNS propagation)
**Cost**: Free for 5 users
**Maintenance**: Minimal, automatic updates