#!/usr/bin/env python3
"""
AUTOMATIC DATA BACKUP AND RESTORE SYSTEM
=========================================
This runs automatically on every app startup to protect data during deployments.
"""

import os
import json
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from organization_app import app, db, StudentData

def auto_backup():
    """Automatically backup data on every run"""
    with app.app_context():
        try:
            # Check if we have data to backup
            student_uploads = StudentData.query.filter_by(is_active=True).all()
            
            if not student_uploads:
                print("📭 No data to backup - skipping backup")
                return False
            
            data = {
                'export_date': datetime.now().isoformat(),
                'student_uploads': [],
                'marks_files': []
            }
            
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
            
            # Backup marks files too
            marks_dir = Path('student_marks')
            if marks_dir.exists():
                for marks_file in marks_dir.glob('*.json'):
                    with open(marks_file, 'r', encoding='utf-8') as f:
                        marks_content = f.read()
                    data['marks_files'].append({
                        'filename': marks_file.name,
                        'content': marks_content
                    })
            
            # Save automatic backup
            backup_dir = Path('auto_backups')
            backup_dir.mkdir(exist_ok=True)
            
            # Keep rolling backup
            backup_file = backup_dir / f"auto_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            # Also save as latest
            latest_file = backup_dir / 'latest_auto_backup.json'
            with open(latest_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            total_students = sum(upload.total_students for upload in student_uploads)
            marks_count = len(data.get('marks_files', []))
            print(f"🔐 AUTO-BACKUP: {len(data['student_uploads'])} classes, {total_students} students, {marks_count} marks files saved")
            return True
            
        except Exception as e:
            print(f"⚠️ Auto-backup warning: {str(e)}")
            return False

def auto_restore():
    """Automatically restore data if database is empty"""
    with app.app_context():
        try:
            # Check if database is empty
            existing = StudentData.query.filter_by(is_active=True).count()
            
            if existing > 0:
                print(f"✅ Database has {existing} classes - no restore needed")
                return False
            
            print("⚠️ DATABASE IS EMPTY - Starting auto-restore...")
            
            # Find latest backup
            backup_files = []
            
            # Check for manual backups
            if os.path.exists('latest_student_backup.json'):
                backup_files.append('latest_student_backup.json')
            
            # Check for auto backups
            auto_backup_dir = Path('auto_backups')
            if auto_backup_dir.exists():
                latest_auto = auto_backup_dir / 'latest_auto_backup.json'
                if latest_auto.exists():
                    backup_files.append(str(latest_auto))
            
            # Find any backup file
            import glob
            backup_files.extend(glob.glob("student_backup_*.json"))
            backup_files.extend(glob.glob("auto_backups/auto_backup_*.json"))
            
            if not backup_files:
                print("❌ No backup files found for auto-restore")
                return False
            
            # Use the most recent backup
            backup_file = sorted(backup_files)[-1]
            print(f"📂 Auto-restoring from: {backup_file}")
            
            with open(backup_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Restore all data
            restored_count = 0
            total_students_restored = 0
            
            for upload_data in data.get('student_uploads', []):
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
                restored_count += 1
                total_students_restored += upload_data['total_students']
            
            db.session.commit()
            
            # Restore marks files too
            marks_restored = 0
            if 'marks_files' in data:
                marks_dir = Path('student_marks')
                marks_dir.mkdir(exist_ok=True)
                
                for marks_data in data['marks_files']:
                    marks_file = marks_dir / marks_data['filename']
                    with open(marks_file, 'w', encoding='utf-8') as f:
                        f.write(marks_data['content'])
                    marks_restored += 1
            
            print(f"✅ AUTO-RESTORE COMPLETE: {restored_count} classes, {total_students_restored} students, {marks_restored} marks files")
            return True
            
        except Exception as e:
            print(f"❌ Auto-restore error: {str(e)}")
            db.session.rollback()
            return False

def run_auto_protection():
    """Main function that runs on app startup"""
    print("\n" + "="*60)
    print("🛡️ DATA PROTECTION SYSTEM STARTING...")
    print("="*60)
    
    # First try to backup current data
    auto_backup()
    
    # Then check if restore is needed
    auto_restore()
    
    print("="*60)
    print("🛡️ DATA PROTECTION COMPLETE")
    print("="*60 + "\n")

if __name__ == '__main__':
    run_auto_protection()