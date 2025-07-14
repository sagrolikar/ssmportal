#!/usr/bin/env python3
import requests
import sys

def test_scssv_login():
    """Test SCSSV login and check if hostel stock management is visible"""
    
    # Start session
    session = requests.Session()
    
    try:
        # Get login page
        print("1. Getting login page...")
        login_page = session.get('http://localhost:5000/login')
        print(f"Login page status: {login_page.status_code}")
        
        # Login as SCSSV user
        print("2. Logging in as SCSSV user...")
        login_data = {
            'username': 'scssv_user',
            'password': 'sainik@123'
        }
        
        login_response = session.post('http://localhost:5000/login', data=login_data)
        print(f"Login response status: {login_response.status_code}")
        
        # Get dashboard
        print("3. Getting dashboard...")
        dashboard = session.get('http://localhost:5000/dashboard')
        print(f"Dashboard status: {dashboard.status_code}")
        
        # Check if SCSSV hostel stock management is present
        dashboard_content = dashboard.text
        
        print("4. Checking for stock record tab...")
        if 'स्टॉक' in dashboard_content or 'stock' in dashboard_content.lower():
            print("✅ Stock record tab found!")
        else:
            print("❌ Stock record tab NOT found")
            
        if 'वस्तिगृह विद्यार्थी स्टॉक व्यवस्थापन' in dashboard_content:
            print("✅ SUCCESS: Hostel stock management system is visible!")
        else:
            print("❌ FAILED: Hostel stock management system NOT visible")
            
        if 'SCSSV Department तुम्ही योग्यरित्या login आहात' in dashboard_content:
            print("✅ SUCCESS: SCSSV department debug alert is visible!")
        else:
            print("❌ FAILED: SCSSV department debug alert NOT visible")
            
        if 'सैनिक विद्यालय' in dashboard_content:
            print("✅ SUCCESS: SCSSV department name is visible!")
        else:
            print("❌ FAILED: SCSSV department name NOT visible")
            
        # Check department code detection
        print("\n5. Checking department code...")
        if 'department.code' in dashboard_content:
            print("✅ Template has department.code references")
        else:
            print("❌ No department.code found in template")
            
        # Save dashboard content for analysis
        with open('scssv_dashboard_content.html', 'w', encoding='utf-8') as f:
            f.write(dashboard_content)
        print("Dashboard content saved to scssv_dashboard_content.html")
            
        print("\n" + "="*50)
        print("SCSSV LOGIN TEST COMPLETED")
        print("="*50)
        
    except Exception as e:
        print(f"Error during test: {e}")

if __name__ == "__main__":
    test_scssv_login()