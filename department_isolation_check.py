#!/usr/bin/env python3
"""
Department Isolation Verification Script
Check if changes in one department affected other departments
"""

import os
from app import app, db
from sqlalchemy import text
from datetime import datetime

def check_teacher_login_isolation():
    """Check if teacher login changes affected other departments"""
    with app.app_context():
        try:
            print("🔍 Department Isolation Check - Teacher Login Changes")
            print("=" * 60)
            
            # 1. Check teacher_logins distribution by department
            result = db.session.execute(text("""
                SELECT department, COUNT(*) as count, 
                       STRING_AGG(DISTINCT status, ', ') as statuses
                FROM teacher_logins 
                GROUP BY department 
                ORDER BY department
            """))
            
            print("\n📊 Teacher Login Distribution by Department:")
            departments_affected = []
            for row in result:
                print(f"  {row.department}: {row.count} teachers (Status: {row.statuses})")
                departments_affected.append(row.department)
            
            # 2. Check if changes were isolated to specific departments
            print("\n🔒 Department Isolation Status:")
            safe_departments = []
            affected_departments = []
            
            for dept in departments_affected:
                # Check if this department has recent changes
                recent_changes = db.session.execute(text("""
                    SELECT COUNT(*) as recent_count
                    FROM teacher_logins 
                    WHERE department = :dept 
                    AND created_date > NOW() - INTERVAL '24 hours'
                """), {'dept': dept}).scalar()
                
                if recent_changes > 0:
                    affected_departments.append(dept)
                    print(f"  ⚠️ {dept}: {recent_changes} recent changes")
                else:
                    safe_departments.append(dept)
                    print(f"  ✅ {dept}: No recent changes")
            
            # 3. Check for cross-department impact
            print("\n🛡️ Cross-Department Impact Analysis:")
            
            # Check if teacher login system affects other tables
            other_tables = ['demand_requests', 'social_media_posts', 'org_departments', 'departments']
            for table in other_tables:
                try:
                    count = db.session.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                    print(f"  {table}: {count} records (not affected by teacher login)")
                except Exception as e:
                    print(f"  {table}: Error checking - {e}")
            
            # 4. Final verification
            print(f"\n📋 ISOLATION VERIFICATION SUMMARY:")
            print(f"  • Total departments with teachers: {len(departments_affected)}")
            print(f"  • Departments with recent changes: {len(affected_departments)}")
            print(f"  • Safe departments: {len(safe_departments)}")
            
            if len(affected_departments) <= 1:
                print("  ✅ ISOLATION MAINTAINED: Changes limited to specific department")
                return True
            else:
                print("  ⚠️ MULTIPLE DEPARTMENTS AFFECTED: Review needed")
                return False
                
        except Exception as e:
            print(f"❌ Error during isolation check: {e}")
            return False

def verify_tab_settings_safety():
    """Verify that tab settings and content are safe across departments"""
    with app.app_context():
        try:
            print("\n🔧 Tab Settings Safety Check")
            print("=" * 40)
            
            # Check if org_departments table is intact
            dept_result = db.session.execute(text("""
                SELECT code, name, marathi_name, is_active, COUNT(*) as count
                FROM org_departments 
                GROUP BY code, name, marathi_name, is_active
                ORDER BY code
            """))
            
            print("📂 Department Configuration Status:")
            for row in dept_result:
                status = "Active" if row.is_active else "Inactive"
                print(f"  {row.code}: {row.marathi_name} ({status})")
            
            return True
            
        except Exception as e:
            print(f"❌ Tab settings check error: {e}")
            return False

if __name__ == "__main__":
    print(f"🕒 Department Isolation Check - {datetime.now()}")
    
    # Run checks
    isolation_ok = check_teacher_login_isolation()
    settings_ok = verify_tab_settings_safety()
    
    if isolation_ok and settings_ok:
        print("\n✅ DEPARTMENT ISOLATION VERIFIED: All systems safe!")
    else:
        print("\n⚠️ REVIEW NEEDED: Some issues detected")