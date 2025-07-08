# संस्कृती संवर्धन मंडळ - Multi-Organization Management System

## 🏢 **Overview:**
Complete organizational management system for **संस्कृती संवर्धन मंडळ** with 5 sub-organizations:

### **Organizations:**
1. **SCSHS** - श्री छत्रपती शिवाजी हायस्कूल
2. **SCSSV** - श्री शाहू सैनिकी विद्यालय  
3. **JBS** - श्री छत्रपती जूनियर बेसिक स्कूल
4. **MES** - मिलेनियम स्कूल
5. **KVK** - कृषी विद्यान केंद्र

## 🎯 **Key Features:**

### **1. लेखा विभाग (Accounts Department)**
#### Fee Management:
- Organization-wise fee collection
- Separate receipt numbering per organization
- Organization-specific fee types
- Cross-organization financial reports

#### Financial Reports:
- Individual organization reports
- Consolidated reports across all organizations
- Comparative analysis between organizations
- Monthly and annual financial summaries

#### Receipt Management:
- Organization-wise receipt search and print
- Receipt deletion (Admin only)
- Organization-specific receipt numbering

### **2. प्रशासन विभाग (Administration Department)**
#### Student Management:
- Organization-wise student database
- Transfer students between organizations
- Organization-specific class/division management
- Academic records per organization

#### Staff Management:
- Organization-wise staff database
- Department assignments
- Cross-organization staff transfers
- Staff performance tracking

#### Academic Records:
- Organization-specific academic calendars
- Exam and grading systems
- Attendance tracking
- Academic reports

## 🚀 **Access URLs:**

### **Main Dashboard:**
- **Multi-Org Dashboard:** `/multi-org`
- **Organization Selection:** First step to select organization
- **Department Modules:** Access specific departments

### **Fee Management (Per Organization):**
- **Fee Collection:** `/fee_collection?org=SCSHS`
- **Reports:** `/reports?org=SCSHS`
- **Settings:** `/settings?org=SCSHS`

## 💡 **Usage Instructions:**

### **Step 1: Organization Selection**
1. Go to `/multi-org` 
2. Select organization from dropdown (SCSHS, SCSSV, JBS, MES, KVK)
3. Click "निवड करा" to confirm selection
4. Organization preference saved in browser

### **Step 2: Department Access**
1. **लेखा विभाग** - Click for financial modules
2. **प्रशासन विभाग** - Click for administrative modules
3. Each module opens with selected organization context

### **Step 3: Module Navigation**
1. **Fee Management** - Organization-specific fee collection
2. **Financial Reports** - Organization-wise or consolidated reports  
3. **Receipt Management** - Organization-specific receipt operations
4. **Student Management** - Organization-wise student database

## 🔧 **Technical Features:**

### **Multi-tenant Architecture:**
- Organization-based data segregation
- Unified admin dashboard
- Role-based access control per organization
- Cross-organization reporting capability

### **Database Structure:**
- `Organization` table with all 5 organizations
- Foreign key relationships to Students, Users, FeeTypes, Receipts
- Organization-specific data filtering
- Consolidated reporting queries

### **Security:**
- Organization-based access control
- Admin rights for cross-organization access
- Department-wise user permissions
- Secure organization switching

## 📋 **Organization Codes:**
- **SCSHS** - श्री छत्रपती शिवाजी हायस्कूल
- **SCSSV** - श्री शाहू सैनिकी विद्यालय
- **JBS** - श्री छत्रपती जूनियर बेसिक स्कूल  
- **MES** - मिलेनियम स्कूल
- **KVK** - कृषी विद्यान केंद्र

## 🎨 **UI Features:**
- Indian tricolor theme (Orange, White, Green)
- Organization-specific branding
- Responsive design for all devices
- Marathi language support
- Intuitive navigation between organizations

---
**Developer:** Advanced Multi-Organization Management System  
**Version:** Multi-Org Dashboard v1.0  
**Date:** $(date +%Y%m%d)