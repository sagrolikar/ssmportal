# 🚀 Deploy to Render.com - Step by Step Guide

## Step 1: Prepare Your Code for GitHub

### Create requirements.txt file (if not exists)
```
Flask==3.0.3
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
openpyxl==3.1.5
pandas==2.2.2
WeasyPrint==62.3
Twilio==9.2.4
Gunicorn==23.0.0
psycopg2-binary==2.9.9
Werkzeug==3.0.4
email-validator==2.1.1
xlsxwriter==3.2.0
```

### Create Procfile (for deployment)
```
web: gunicorn main:app --bind 0.0.0.0:$PORT
```

## Step 2: GitHub Setup

1. **Create GitHub Account** (if you don't have)
   - Go to github.com
   - Sign up with email

2. **Create New Repository**
   - Click "New Repository"
   - Name: `sanskruti-management-system`
   - Make it Public
   - Click "Create Repository"

3. **Upload Your Code**
   - Download all files from current Replit
   - Upload to GitHub repository
   - Include: app.py, main.py, models.py, config.py, templates/, static/, etc.

## Step 3: Deploy to Render

1. **Go to Render.com**
   - Sign up with GitHub account
   - Click "Connect GitHub"

2. **Create New Web Service**
   - Click "New +" → "Web Service"
   - Select your `sanskruti-management-system` repository
   - Click "Connect"

3. **Configure Deployment**
   ```
   Name: sanskruti-management
   Environment: Python 3
   Build Command: pip install -r requirements.txt
   Start Command: gunicorn main:app --bind 0.0.0.0:$PORT
   ```

4. **Set Environment Variables**
   ```
   DATABASE_URL: (Render will provide PostgreSQL)
   SESSION_SECRET: your_secret_key_here
   ```

5. **Deploy**
   - Click "Create Web Service"
   - Wait 5-10 minutes for deployment

## Step 4: Your Live Website

After deployment, you'll get:
- **Free URL**: `https://sanskruti-management.onrender.com`
- **24/7 Available**: Always online
- **Professional**: No Replit branding
- **Fast**: Global CDN included

## Step 5: Custom Domain (Optional)

If you want your own domain:
1. Buy domain from Namecheap/GoDaddy
2. In Render dashboard → Custom Domains
3. Add your domain
4. Update DNS settings as instructed

## Benefits:

✅ **Free Forever** - No monthly charges
✅ **Professional URL** - Looks official
✅ **Always Online** - 99.9% uptime
✅ **Auto SSL** - HTTPS included
✅ **Auto Updates** - GitHub sync
✅ **PostgreSQL** - Production database included

## Your System Features (All Working):

- 🏛️ All 8 Departments
- 💰 Complete Fee Management
- 👥 Student Management
- 📊 Reports & Analytics
- 📱 Mobile Responsive
- 🔐 Secure Authentication

**Timeline: 30 minutes setup → Permanent website live!**

Would you like me to help with any specific step?