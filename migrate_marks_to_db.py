#!/usr/bin/env python3
"""
MIGRATE MARKS FILES TO DATABASE
================================
यह script सारे marks files को database में permanently save करेगा
"""

import json
import os
from pathlib import Path
from organization_app import app, db, MarksData

def migrate_marks_files():
    """Migrate all marks files from student_marks folder to database"""
    with app.app_context():
        try:
            marks_dir = Path('student_marks')
            if not marks_dir.exists():
                print("❌ No student_marks directory found")
                return
            
            marks_files = list(marks_dir.glob('*.json'))
            if not marks_files:
                print("❌ No marks files found")
                return
            
            print(f"📂 Found {len(marks_files)} marks files to migrate")
            migrated_count = 0
            
            for marks_file in marks_files:
                try:
                    # Parse filename to extract metadata
                    # Format: ghatak_5th_D_मराठी_चाचणी 1_20250823_121721.json
                    filename = marks_file.stem  # Without .json
                    parts = filename.split('_')
                    
                    if len(parts) < 4:
                        print(f"⚠️ Skipping invalid filename: {marks_file.name}")
                        continue
                    
                    # Extract components
                    exam_type = parts[0]  # ghatak, first_term, second_term
                    standard = parts[1]  # 5th, 6th, etc.
                    division = parts[2]  # A, B, C, D
                    
                    # Subject and test name might have underscores, so join remaining parts
                    remaining_parts = parts[3:]
                    # Remove timestamp parts (last two elements if they look like dates)
                    if len(remaining_parts) >= 2 and remaining_parts[-1].isdigit() and remaining_parts[-2].isdigit():
                        remaining_parts = remaining_parts[:-2]
                    
                    # Join remaining parts to get subject and test name
                    subject_test = ' '.join(remaining_parts)
                    
                    # Try to split subject and test name
                    # Common patterns: "मराठी चाचणी 1", "English Unit Test 1"
                    if 'चाचणी' in subject_test:
                        parts = subject_test.split('चाचणी')
                        subject = parts[0].strip()
                        test_name = 'चाचणी' + (parts[1] if len(parts) > 1 else '')
                    elif 'Test' in subject_test or 'test' in subject_test:
                        parts = subject_test.split('Test' if 'Test' in subject_test else 'test')
                        subject = parts[0].strip()
                        test_name = 'Test' + (parts[1] if len(parts) > 1 else '')
                    else:
                        # Default split
                        subject = subject_test.split()[0] if subject_test else 'Unknown'
                        test_name = ' '.join(subject_test.split()[1:]) if len(subject_test.split()) > 1 else 'Test 1'
                    
                    class_name = f"{standard} {division}"
                    
                    # Read marks data
                    with open(marks_file, 'r', encoding='utf-8') as f:
                        marks_content = json.load(f)
                    
                    # Extract marks info
                    marks_data = marks_content.get('marks', {})
                    max_marks = marks_content.get('max_marks', 20 if exam_type == 'ghatak' else 100)
                    teacher_name = marks_content.get('teacher', 'unknown')
                    
                    # Check if already exists in database
                    existing = MarksData.query.filter_by(
                        class_name=class_name,
                        exam_type=exam_type,
                        subject=subject,
                        test_name=test_name.strip(),
                        is_active=True
                    ).first()
                    
                    if existing:
                        # Update existing record
                        existing.marks_json_data = json.dumps(marks_data, ensure_ascii=False)
                        existing.total_students = len(marks_data)
                        existing.max_marks = max_marks
                        existing.backup_file_path = str(marks_file)
                        print(f"✅ Updated: {class_name} - {subject} - {test_name}")
                    else:
                        # Create new record
                        marks_record = MarksData(
                            class_name=class_name,
                            standard=standard,
                            division=division,
                            exam_type=exam_type,
                            subject=subject,
                            test_name=test_name.strip(),
                            marks_json_data=json.dumps(marks_data, ensure_ascii=False),
                            total_students=len(marks_data),
                            max_marks=max_marks,
                            teacher_username=teacher_name,
                            department='SCSHS',
                            backup_file_path=str(marks_file),
                            is_active=True
                        )
                        db.session.add(marks_record)
                        print(f"✅ Migrated: {class_name} - {subject} - {test_name}")
                    
                    migrated_count += 1
                    
                except Exception as e:
                    print(f"❌ Error migrating {marks_file.name}: {str(e)}")
                    continue
            
            # Commit all changes
            db.session.commit()
            
            print(f"\n🎉 SUCCESS! Migrated {migrated_count} marks files to database")
            
            # Verify migration
            total_marks_records = MarksData.query.filter_by(is_active=True).count()
            print(f"📊 Total marks records in database: {total_marks_records}")
            
        except Exception as e:
            print(f"❌ Migration failed: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()

if __name__ == '__main__':
    print("="*60)
    print("📦 MARKS MIGRATION TO DATABASE")
    print("="*60)
    migrate_marks_files()