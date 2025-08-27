#!/usr/bin/env python3
"""
स्टूडेंट डेटा बैकअप और रिस्टोर सिस्टम
=====================================
यह script सभी student data को backup और restore करता है।

Usage:
1. Deployment से पहले: python student_data_backup.py export
2. Deployment के बाद: python student_data_backup.py import
"""

import json
import os
import sys
from datetime import datetime
from organization_app import app, db, StudentData

def export_data():
    """Export all student data from database to JSON file"""
    with app.app_context():
        try:
            data = {
                'export_date': datetime.now().isoformat(),
                'student_uploads': []
            }
            
            # Export all StudentData uploads
            student_uploads = StudentData.query.filter_by(is_active=True).all()
            
            for upload in student_uploads:
                data['student_uploads'].append({
                    'teacher_username': upload.teacher_username,
                    'teacher_id': upload.teacher_id,
                    'class_name': upload.class_name,
                    'standard': upload.standard,
                    'division': upload.division,
                    'department': upload.department,
                    'file_name': upload.file_name,
                    'student_json_data': upload.student_json_data,
                    'total_students': upload.total_students,
                    'is_active': upload.is_active
                })
            
            # Save to file with timestamp
            backup_file = f"student_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            # Also save a copy as latest backup
            with open('latest_student_backup.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            total_students = sum(upload.total_students for upload in student_uploads)
            
            print(f"✅ स्टूडेंट डेटा बैकअप सफल!")
            print(f"📂 फ़ाइल: {backup_file}")
            print(f"📊 Export किया गया:")
            print(f"   - {len(data['student_uploads'])} classes")
            print(f"   - कुल {total_students} विद्यार्थी")
            
            return backup_file
            
        except Exception as e:
            print(f"❌ Export error: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

def import_data(filename=None):
    """Import student data from JSON file to database"""
    with app.app_context():
        try:
            # Use latest backup if filename not specified
            if not filename:
                if os.path.exists('latest_student_backup.json'):
                    filename = 'latest_student_backup.json'
                else:
                    import glob
                    backup_files = glob.glob("student_backup_*.json")
                    if not backup_files:
                        print("❌ कोई backup file नहीं मिली!")
                        print("पहले 'python student_data_backup.py export' run करें")
                        return
                    filename = sorted(backup_files)[-1]
            
            print(f"📂 Import कर रहे हैं: {filename}")
            
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Import StudentData uploads
            upload_count = 0
            update_count = 0
            total_students_imported = 0
            
            for upload_data in data.get('student_uploads', []):
                # Check if upload already exists
                existing = StudentData.query.filter_by(
                    teacher_username=upload_data['teacher_username'],
                    class_name=upload_data['class_name'],
                    department=upload_data.get('department', 'SCSHS')
                ).first()
                
                if existing:
                    # Update existing record
                    existing.student_json_data = upload_data['student_json_data']
                    existing.total_students = upload_data['total_students']
                    existing.last_updated = datetime.utcnow()
                    existing.is_active = True
                    update_count += 1
                    total_students_imported += upload_data['total_students']
                    print(f"   ✓ Updated: {upload_data['class_name']} ({upload_data['total_students']} students)")
                else:
                    # Create new record
                    upload = StudentData(
                        teacher_username=upload_data['teacher_username'],
                        teacher_id=upload_data['teacher_id'],
                        class_name=upload_data['class_name'],
                        standard=upload_data['standard'],
                        division=upload_data['division'],
                        department=upload_data.get('department', 'SCSHS'),
                        file_name=upload_data['file_name'],
                        student_json_data=upload_data['student_json_data'],
                        total_students=upload_data['total_students'],
                        is_active=upload_data.get('is_active', True)
                    )
                    db.session.add(upload)
                    upload_count += 1
                    total_students_imported += upload_data['total_students']
                    print(f"   ✓ Added: {upload_data['class_name']} ({upload_data['total_students']} students)")
            
            # Commit all changes
            db.session.commit()
            
            print(f"\n✅ डेटा import सफल!")
            print(f"📊 Import Summary:")
            print(f"   - {upload_count} नए classes added")
            print(f"   - {update_count} classes updated")
            print(f"   - कुल {total_students_imported} विद्यार्थी imported")
            
        except Exception as e:
            print(f"❌ Import error: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            sys.exit(1)

def check_current_data():
    """Check current data in database"""
    with app.app_context():
        try:
            uploads = StudentData.query.filter_by(is_active=True).all()
            
            print(f"\n📊 Current Database Status:")
            print(f"=" * 50)
            
            if not uploads:
                print("❌ कोई data नहीं मिला!")
                return
            
            total_students = 0
            for upload in uploads:
                print(f"✓ {upload.class_name}: {upload.total_students} students (Teacher: {upload.teacher_username})")
                total_students += upload.total_students
            
            print(f"=" * 50)
            print(f"Total: {len(uploads)} classes, {total_students} students")
            
        except Exception as e:
            print(f"❌ Check error: {str(e)}")

def main():
    if len(sys.argv) < 2:
        print("\n🎯 Student Data Backup/Restore Tool")
        print("=" * 40)
        print("Usage:")
        print("  python student_data_backup.py export    - Backup current data")
        print("  python student_data_backup.py import    - Restore data from backup")
        print("  python student_data_backup.py check     - Check current database")
        print("\n⚠️  IMPORTANT: Run 'export' before deployment!")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'export':
        export_data()
    elif command == 'import':
        filename = sys.argv[2] if len(sys.argv) > 2 else None
        import_data(filename)
    elif command == 'check':
        check_current_data()
    else:
        print(f"Unknown command: {command}")
        print("Use 'export', 'import', or 'check'")
        sys.exit(1)

if __name__ == '__main__':
    main()