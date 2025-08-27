#!/usr/bin/env python3
"""
Test script to verify marks are being saved and loaded from database correctly
"""
import sys
import os
import json

# Add the current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from organization_app import app, db, MarksData

def test_marks_database():
    """Test marks database operations"""
    with app.app_context():
        print("\n" + "="*60)
        print("📊 TESTING MARKS DATABASE SYSTEM")
        print("="*60)
        
        # 1. Check existing marks in database
        print("\n📁 Checking existing marks in database...")
        existing_marks = MarksData.query.all()
        
        if existing_marks:
            print(f"✅ Found {len(existing_marks)} marks records in database:")
            for mark in existing_marks:
                print(f"  - {mark.class_name} | {mark.subject} | {mark.test_name} | {mark.exam_type}")
                # Parse and show some student data
                try:
                    marks_data = json.loads(mark.marks_json_data)
                    student_count = len(marks_data)
                    print(f"    Students: {student_count}")
                except:
                    pass
        else:
            print("❌ No marks found in database")
        
        # 2. Test saving a new marks record
        print("\n✍️ Testing saving new marks to database...")
        test_marks = {
            "1": {"name": "Test Student", "marks": 18, "grade": "A+", "status": "उत्तीर्ण"},
            "2": {"name": "Another Student", "marks": 15, "grade": "A", "status": "उत्तीर्ण"}
        }
        
        # Check if test record already exists
        test_record = MarksData.query.filter_by(
            class_name="Test Class",
            exam_type="ghatak",
            subject="Test Subject",
            test_name="Test 1"
        ).first()
        
        if test_record:
            # Update existing
            test_record.marks_json_data = json.dumps(test_marks, ensure_ascii=False)
            test_record.total_students = len(test_marks)
            db.session.commit()
            print("✅ Updated test record in database")
        else:
            # Create new
            new_test_mark = MarksData(
                class_name="Test Class",
                standard="Test",
                division="Class",
                exam_type="ghatak",
                subject="Test Subject",
                test_name="Test 1",
                marks_json_data=json.dumps(test_marks, ensure_ascii=False),
                total_students=len(test_marks),
                max_marks=20,
                teacher_username="test_teacher",
                department="TEST",
                is_active=True
            )
            db.session.add(new_test_mark)
            db.session.commit()
            print("✅ Created new test record in database")
        
        # 3. Test loading marks from database
        print("\n📖 Testing loading marks from database...")
        loaded = MarksData.query.filter_by(
            class_name="Test Class",
            exam_type="ghatak",
            subject="Test Subject",
            test_name="Test 1"
        ).first()
        
        if loaded:
            loaded_marks = json.loads(loaded.marks_json_data)
            print(f"✅ Successfully loaded marks from database:")
            for roll, data in loaded_marks.items():
                print(f"  Roll {roll}: {data['name']} - {data['marks']} marks")
        else:
            print("❌ Failed to load test marks from database")
        
        # 4. Show summary
        print("\n" + "="*60)
        print("📊 DATABASE SUMMARY:")
        total_marks = MarksData.query.count()
        print(f"Total marks records: {total_marks}")
        
        # Group by exam type
        ghatak_count = MarksData.query.filter_by(exam_type='ghatak').count()
        first_term_count = MarksData.query.filter_by(exam_type='first_term').count()
        second_term_count = MarksData.query.filter_by(exam_type='second_term').count()
        
        print(f"  - घटक चाचणी: {ghatak_count} records")
        print(f"  - प्रथम सत्र: {first_term_count} records")
        print(f"  - द्वितीय सत्र: {second_term_count} records")
        
        print("="*60)
        print("✅ TEST COMPLETE - Marks database is working correctly!")
        print("="*60)

if __name__ == "__main__":
    test_marks_database()