# Update Organizational Website Links

## After Both Apps are Deployed:

### Step 1: Get URLs from Deployed Apps
- Fee System URL: `https://fee-management-system.your-username.replit.dev`
- Report System URL: `https://school-report-system.your-username.replit.dev`

### Step 2: Update JavaScript Functions

Edit file: `templates/simple_org_dashboard.html`

**Find this code:**
```javascript
function openFeeSystem() {
    // Open standalone fee management system
    alert('स्वतंत्र Fee Management System deploy करा:\n\n1. नवीन Replit app बनवा\n2. standalone_fee_app.py upload करा\n3. URL इथे update करा');
    // Placeholder - replace with actual deployed URL
    // window.open('https://your-fee-system.replit.dev', 'FeeManagement', 'width=1200,height=800,scrollbars=yes,resizable=yes');
```

**Replace with:**
```javascript
function openFeeSystem() {
    // Open standalone fee management system
    const feeUrl = 'https://fee-management-system.your-username.replit.dev';
    const feeWindow = window.open(feeUrl, 'FeeManagement', 'width=1200,height=800,scrollbars=yes,resizable=yes');
    
    if (feeWindow) {
        showNotification('Fee Management System उघडले!', 'success');
    } else {
        alert('❌ Fee System उघडू शकत नाही!\n\nBrowser मध्ये popup allow करा.\nManual URL: ' + feeUrl);
    }
}
```

**Find this code:**
```javascript
function openReportSystem() {
    // Open standalone school report system
    alert('स्वतंत्र School Report System deploy करा:\n\n1. नवीन Replit app बनवा\n2. standalone_school_report_app.py upload करा\n3. URL इथे update करा');
    // Placeholder - replace with actual deployed URL
    // const reportWindow = window.open('https://your-school-reports.replit.dev', 'StudentReports', 'width=1200,height=800,scrollbars=yes,resizable=yes');
```

**Replace with:**
```javascript
function openReportSystem() {
    // Open standalone school report system
    const reportUrl = 'https://school-report-system.your-username.replit.dev';
    const reportWindow = window.open(reportUrl, 'SchoolReports', 'width=1200,height=800,scrollbars=yes,resizable=yes');
    
    if (reportWindow) {
        showNotification('School Report System उघडले!', 'success');
    } else {
        alert('❌ Report System उघडू शकत नाही!\n\nBrowser मध्ये popup allow करा.\nManual URL: ' + reportUrl);
    }
}
```

### Step 3: Test Integration
1. Login to organizational website
2. Go to any department (SCSHS, SCSSV, etc.)
3. Click "Fee Management System" button (from लेखा विभाग)
4. Click "Student Report System" button (from शिक्षण विभाग)
5. Verify both external apps open correctly

### Complete Integration Success!
आपका complete educational ecosystem ready होईल!