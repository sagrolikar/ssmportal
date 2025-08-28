#!/usr/bin/env python3
"""
Script to migrate existing marks from JSON files to database
This ensures marks persist across redeployments
"""

import json
import os
import glob
from datetime import datetime
from organization_app import db, app, GhatakMarks, FirstTermMarks, SecondTermMarks

def migrate_marks_to_database():
    """Migrate all existing marks from JSON files to database"""
    
    with app.app_context():
        marks_dir = 'student_marks'
        if not os.path.exists(marks_dir):
            print("No student_marks directory found")
            return
        
        # Find all JSON files
        json_files = glob.glob(os.path.join(marks_dir, '*.json'))
        print(f"\n🔍 Found {len(json_files)} marks files to migrate\n")
        
        total_migrated = 0
        
        for file_path in json_files:
            try:
                filename = os.path.basename(file_path)
                print(f"📁 Processing: {filename}")
                
                with open(file_path, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                
                test_info = file_data.get('test_info', {})
                marks_data = file_data.get('marks_data', [])
                
                # Determine file type and migrate accordingly
                if filename.startswith('ghatak_'):
                    # Migrate घटक चाचणी marks
                    test_no = test_info.get('test_no', 'चाचणी 1')
                    subject = test_info.get('subject', '')
                    standard = test_info.get('standard', '')
                    division = test_info.get('division', '')
                    
                    # Check if already migrated
                    existing = GhatakMarks.query.filter_by(
                        standard=standard,
                        division=division,
                        test_no=test_no,
                        subject=subject
                    ).first()
                    
                    if not existing:
                        migrated_count = 0
                        for student_data in marks_data:
                            mark_entry = GhatakMarks(
                                roll_no=str(student_data.get('roll_no', '')),
                                name=student_data.get('name', ''),
                                standard=standard,
                                division=division,
                                test_no=test_no,
                                subject=subject,
                                marks=student_data.get('marks', 0),
                                grade=student_data.get('grade', 'A+'),
                                status=student_data.get('status', 'उत्तीर्ण')
                            )
                            db.session.add(mark_entry)
                            migrated_count += 1
                        
                        db.session.commit()
                        total_migrated += migrated_count
                        print(f"   ✅ Migrated {migrated_count} Ghatak marks to database")
                    else:
                        print(f"   ⏩ Already migrated, skipping")
                        
                elif filename.startswith('first_term_'):
                    # Migrate प्रथम सत्र marks
                    subject = test_info.get('subject', '')
                    standard = test_info.get('standard', '')
                    division = test_info.get('division', '')
                    
                    # Check if already migrated
                    existing = FirstTermMarks.query.filter_by(
                        standard=standard,
                        division=division,
                        subject=subject
                    ).first()
                    
                    if not existing:
                        migrated_count = 0
                        for student_data in marks_data:
                            mark_entry = FirstTermMarks(
                                roll_no=str(student_data.get('roll_no', '')),
                                name=student_data.get('name', ''),
                                standard=standard,
                                division=division,
                                subject=subject,
                                marks=student_data.get('marks', 0),
                                grade=student_data.get('grade', 'A+'),
                                status=student_data.get('status', 'उत्तीर्ण')
                            )
                            db.session.add(mark_entry)
                            migrated_count += 1
                        
                        db.session.commit()
                        total_migrated += migrated_count
                        print(f"   ✅ Migrated {migrated_count} First Term marks to database")
                    else:
                        print(f"   ⏩ Already migrated, skipping")
                        
                elif filename.startswith('second_term_'):
                    # Migrate द्वितीय सत्र marks
                    subject = test_info.get('subject', '')
                    standard = test_info.get('standard', '')
                    division = test_info.get('division', '')
                    
                    # Check if already migrated
                    existing = SecondTermMarks.query.filter_by(
                        standard=standard,
                        division=division,
                        subject=subject
                    ).first()
                    
                    if not existing:
                        migrated_count = 0
                        for student_data in marks_data:
                            mark_entry = SecondTermMarks(
                                roll_no=str(student_data.get('roll_no', '')),
                                name=student_data.get('name', ''),
                                standard=standard,
                                division=division,
                                subject=subject,
                                marks=student_data.get('marks', 0),
                                grade=student_data.get('grade', 'A+'),
                                status=student_data.get('status', 'उत्तीर्ण')
                            )
                            db.session.add(mark_entry)
                            migrated_count += 1
                        
                        db.session.commit()
                        total_migrated += migrated_count
                        print(f"   ✅ Migrated {migrated_count} Second Term marks to database")
                    else:
                        print(f"   ⏩ Already migrated, skipping")
                        
            except Exception as e:
                print(f"   ❌ Error processing {filename}: {str(e)}")
                continue
        
        print(f"\n🎉 Migration complete! Total marks migrated: {total_migrated}")
        
        # Verify migration
        ghatak_count = GhatakMarks.query.count()
        first_term_count = FirstTermMarks.query.count()
        second_term_count = SecondTermMarks.query.count()
        
        print(f"\n📊 Database Statistics:")
        print(f"   - Ghatak Marks: {ghatak_count}")
        print(f"   - First Term Marks: {first_term_count}")
        print(f"   - Second Term Marks: {second_term_count}")
        print(f"   - Total Marks in Database: {ghatak_count + first_term_count + second_term_count}")

if __name__ == "__main__":
    migrate_marks_to_database()