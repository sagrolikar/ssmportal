#!/usr/bin/env python3
"""
Create separate exam participation files for tab-specific student management
"""
import json
import os

def create_exam_participation_files():
    """Create participation files for each exam type from master student list"""
    
    # Read master student file
    master_file = 'temp_uploads/students_shital_5th.json'
    if not os.path.exists(master_file):
        print(f"Master file {master_file} not found!")
        return
    
    with open(master_file, 'r', encoding='utf-8') as f:
        students = json.load(f)
    
    print(f"Found {len(students)} students in master file")
    
    # Create participation files for each exam type
    exam_types = {
        'first_exam': 'प्रथम सत्र परीक्षा',
        'second_exam': 'द्वितीय सत्र परीक्षा', 
        'unit_test_1': 'घटक चाचणी १',
        'unit_test_2': 'घटक चाचणी २',
        'unit_test_3': 'घटक चाचणी ३',
        'unit_test_4': 'घटक चाचणी ४'
    }
    
    # Create participation directory
    os.makedirs('temp_uploads/exam_participation', exist_ok=True)
    
    for exam_key, exam_name in exam_types.items():
        # Extract only roll numbers for participation
        participation = []
        for student in students:
            participation.append({
                'roll_no': student['roll_no'],
                'student_id': student.get('student_id', ''),
                'name': student.get('marathi_name', student.get('english_name', '')),
                'standard': student.get('standard', '5 A'),
                'participating': True,
                'exam_type': exam_key,
                'exam_name': exam_name
            })
        
        # Save participation file
        participation_file = f'temp_uploads/exam_participation/{exam_key}_participation.json'
        with open(participation_file, 'w', encoding='utf-8') as f:
            json.dump(participation, f, ensure_ascii=False, indent=2)
        
        print(f"Created {participation_file} with {len(participation)} participants")

if __name__ == '__main__':
    create_exam_participation_files()