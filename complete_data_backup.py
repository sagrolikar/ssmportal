#!/usr/bin/env python3
"""
COMPLETE DATA BACKUP SYSTEM - Students + Marks
===============================================
यह script students और marks दोनों का backup/restore करता है।

Usage:
1. Before deployment: python complete_data_backup.py export
2. After deployment: python complete_data_backup.py import
"""

import json
import os
import sys
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from organization_app import app, db, StudentData

def export_all_data():
    """Export students from database + marks files"""
    with app.app_context():
        try:
            backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = f"backup_{backup_timestamp}"
            os.makedirs(backup_dir, exist_ok=True)
            
            print("="*60)
            print("📦 COMPLETE DATA BACKUP STARTING...")
            print("="*60)
            
            # 1. Export Student Data from Database
            print("\n📚 Backing up Student Data...")
            data = {
                'export_date': datetime.now().isoformat(),
                'student_uploads': []
            }
            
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
            
            # Save student data
            student_file = os.path.join(backup_dir, 'students.json')
            with open(student_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            total_students = sum(upload.total_students for upload in student_uploads)
            print(f"✅ {len(data['student_uploads'])} classes, {total_students} students backed up")
            
            # 2. Backup Marks Files
            print("\n📝 Backing up Marks Data...")
            marks_dir = 'student_marks'
            marks_backup_dir = os.path.join(backup_dir, 'marks')
            marks_count = 0
            
            if os.path.exists(marks_dir):
                # Copy entire marks directory
                shutil.copytree(marks_dir, marks_backup_dir)
                marks_files = list(Path(marks_backup_dir).glob('*.json'))
                marks_count = len(marks_files)
                
                # Count marks by type
                ghatak_count = len([f for f in marks_files if 'ghatak' in f.name])
                first_term_count = len([f for f in marks_files if 'first_term' in f.name])
                second_term_count = len([f for f in marks_files if 'second_term' in f.name])
                
                print(f"✅ Marks backed up:")
                print(f"   - घटक चाचणी: {ghatak_count} files")
                print(f"   - प्रथम सत्र: {first_term_count} files")
                print(f"   - द्वितीय सत्र: {second_term_count} files")
                print(f"   - Total: {marks_count} marks files")
            else:
                os.makedirs(marks_backup_dir)
                print("⚠️ No marks directory found")
            
            # 3. Create ZIP Archive
            print("\n📦 Creating backup archive...")
            zip_filename = f"complete_backup_{backup_timestamp}.zip"
            
            with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add all files from backup directory
                for root, dirs, files in os.walk(backup_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, backup_dir)
                        zipf.write(file_path, arcname)
            
            # Also create latest backup
            shutil.copy(zip_filename, 'latest_complete_backup.zip')
            
            # Clean up temporary directory
            shutil.rmtree(backup_dir)
            
            print(f"\n✅ BACKUP COMPLETE!")
            print(f"📂 Backup file: {zip_filename}")
            print(f"📊 Summary:")
            print(f"   - {len(data['student_uploads'])} classes")
            print(f"   - {total_students} students")
            print(f"   - {marks_count} marks files")
            
            return zip_filename
            
        except Exception as e:
            print(f"❌ Backup error: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

def import_all_data(filename=None):
    """Import students to database + restore marks files"""
    with app.app_context():
        try:
            # Find backup file
            if not filename:
                if os.path.exists('latest_complete_backup.zip'):
                    filename = 'latest_complete_backup.zip'
                else:
                    import glob
                    backup_files = glob.glob("complete_backup_*.zip")
                    if not backup_files:
                        print("❌ No backup file found!")
                        print("Run 'python complete_data_backup.py export' first")
                        return
                    filename = sorted(backup_files)[-1]
            
            print("="*60)
            print(f"📦 COMPLETE DATA RESTORE STARTING...")
            print(f"📂 File: {filename}")
            print("="*60)
            
            # Extract backup
            temp_dir = f"restore_temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            with zipfile.ZipFile(filename, 'r') as zipf:
                zipf.extractall(temp_dir)
            
            # 1. Restore Student Data
            print("\n📚 Restoring Student Data...")
            student_file = os.path.join(temp_dir, 'students.json')
            
            if os.path.exists(student_file):
                with open(student_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                upload_count = 0
                update_count = 0
                total_students_restored = 0
                
                for upload_data in data.get('student_uploads', []):
                    # Check if exists
                    existing = StudentData.query.filter_by(
                        teacher_username=upload_data['teacher_username'],
                        class_name=upload_data['class_name'],
                        department=upload_data.get('department', 'SCSHS')
                    ).first()
                    
                    if existing:
                        # Update
                        existing.student_json_data = upload_data['student_json_data']
                        existing.total_students = upload_data['total_students']
                        existing.last_updated = datetime.utcnow()
                        existing.is_active = True
                        update_count += 1
                    else:
                        # Create new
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
                    
                    total_students_restored += upload_data['total_students']
                
                db.session.commit()
                
                print(f"✅ Students restored:")
                print(f"   - {upload_count} new classes added")
                print(f"   - {update_count} classes updated")
                print(f"   - Total {total_students_restored} students")
            
            # 2. Restore Marks Files
            print("\n📝 Restoring Marks Data...")
            marks_source = os.path.join(temp_dir, 'marks')
            marks_dest = 'student_marks'
            
            if os.path.exists(marks_source):
                # Create marks directory if not exists
                os.makedirs(marks_dest, exist_ok=True)
                
                # Copy all marks files
                marks_restored = 0
                for file in Path(marks_source).glob('*.json'):
                    dest_file = os.path.join(marks_dest, file.name)
                    shutil.copy2(file, dest_file)
                    marks_restored += 1
                
                # Count by type
                marks_files = list(Path(marks_dest).glob('*.json'))
                ghatak_count = len([f for f in marks_files if 'ghatak' in f.name])
                first_term_count = len([f for f in marks_files if 'first_term' in f.name])
                second_term_count = len([f for f in marks_files if 'second_term' in f.name])
                
                print(f"✅ Marks restored:")
                print(f"   - घटक चाचणी: {ghatak_count} files")
                print(f"   - प्रथम सत्र: {first_term_count} files")
                print(f"   - द्वितीय सत्र: {second_term_count} files")
                print(f"   - Total: {marks_restored} marks files")
            else:
                print("⚠️ No marks data in backup")
            
            # Clean up temp directory
            shutil.rmtree(temp_dir)
            
            print("\n✅ RESTORE COMPLETE!")
            print("📊 All data successfully restored")
            
        except Exception as e:
            print(f"❌ Restore error: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            sys.exit(1)

def check_current_data():
    """Check current data status"""
    with app.app_context():
        try:
            print("\n" + "="*60)
            print("📊 CURRENT DATA STATUS")
            print("="*60)
            
            # Check students
            uploads = StudentData.query.filter_by(is_active=True).all()
            
            if uploads:
                print("\n📚 Student Data:")
                total_students = 0
                for upload in uploads:
                    print(f"   ✓ {upload.class_name}: {upload.total_students} students")
                    total_students += upload.total_students
                print(f"   Total: {len(uploads)} classes, {total_students} students")
            else:
                print("\n❌ No student data found")
            
            # Check marks
            marks_dir = 'student_marks'
            if os.path.exists(marks_dir):
                marks_files = list(Path(marks_dir).glob('*.json'))
                
                if marks_files:
                    print("\n📝 Marks Data:")
                    ghatak_count = len([f for f in marks_files if 'ghatak' in f.name])
                    first_term_count = len([f for f in marks_files if 'first_term' in f.name])
                    second_term_count = len([f for f in marks_files if 'second_term' in f.name])
                    
                    print(f"   - घटक चाचणी: {ghatak_count} files")
                    print(f"   - प्रथम सत्र: {first_term_count} files")
                    print(f"   - द्वितीय सत्र: {second_term_count} files")
                    print(f"   Total: {len(marks_files)} marks files")
                else:
                    print("\n❌ No marks files found")
            else:
                print("\n❌ No marks directory found")
            
            print("="*60)
            
        except Exception as e:
            print(f"❌ Check error: {str(e)}")

def main():
    if len(sys.argv) < 2:
        print("\n🎯 Complete Data Backup/Restore Tool")
        print("=" * 50)
        print("Usage:")
        print("  python complete_data_backup.py export  - Backup all data")
        print("  python complete_data_backup.py import  - Restore all data")
        print("  python complete_data_backup.py check   - Check current data")
        print("\n⚠️  IMPORTANT: This backs up BOTH students AND marks!")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'export':
        export_all_data()
    elif command == 'import':
        filename = sys.argv[2] if len(sys.argv) > 2 else None
        import_all_data(filename)
    elif command == 'check':
        check_current_data()
    else:
        print(f"Unknown command: {command}")
        print("Use 'export', 'import', or 'check'")
        sys.exit(1)

if __name__ == '__main__':
    main()