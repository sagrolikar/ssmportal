"""
Simple upload function specifically for new format: S.No, Class, Division, Student Name
"""
import pandas as pd
from app import db
from models import Student
import uuid

def process_new_format_file(file_path):
    """
    Process Excel file with new format columns
    Expected: S.No, Class, Division, Student Name
    """
    try:
        # Read the Excel file
        df = pd.read_excel(file_path)
        print(f"Processing new format file with {len(df)} rows")
        
        # Skip header row and process data
        students_added = 0
        
        for index, row in df.iterrows():
            try:
                # Get student name from "Student Name" column
                student_name = str(row['Student Name']).strip() if pd.notna(row['Student Name']) else ''
                
                # Skip empty rows or header rows
                if not student_name or student_name.lower() in ['student name', 'नाव', 'name']:
                    print(f"Skipping row {index + 1}: empty or header row")
                    continue
                
                # Get class and division
                class_value = str(row['Class']).strip() if pd.notna(row['Class']) else '1'
                division_value = str(row['Division']).strip() if pd.notna(row['Division']) else 'A'
                
                # Clean class value (remove 'th', 'st', etc.)
                if 'th' in class_value.lower():
                    class_value = class_value.lower().replace('th', '').strip()
                
                # Ensure class is numeric
                try:
                    class_num = int(float(class_value))
                    class_value = str(class_num)
                except:
                    class_value = '1'
                
                # Ensure division is uppercase
                division_value = division_value.upper()
                
                # Generate unique admission number
                admission_number = f"{class_value}{division_value}-{str(uuid.uuid4())[:6].upper()}"
                
                # Check if student already exists
                existing_student = Student.query.filter_by(
                    name=student_name,
                    standard=class_value,
                    division=division_value
                ).first()
                
                if existing_student:
                    print(f"Student already exists: {student_name}")
                    continue
                
                # Create new student
                new_student = Student(
                    name=student_name,
                    roll_number=f"{class_value}{division_value}{str(students_added + 1).zfill(3)}",
                    standard=class_value,
                    division=division_value,
                    admission_number=admission_number,
                    mobile_number=''
                )
                
                db.session.add(new_student)
                students_added += 1
                print(f"Added student: {student_name}, Class: {class_value}, Division: {division_value}")
                
            except Exception as e:
                print(f"Error processing row {index + 1}: {e}")
                continue
        
        # Commit all changes
        if students_added > 0:
            db.session.commit()
            print(f"Successfully added {students_added} students")
            return True, f"यशस्वीरित्या {students_added} नवीन विद्यार्थी आयात केले."
        else:
            return False, "कोणतेही नवीन विद्यार्थी आयात केले नाहीत."
        
    except Exception as e:
        db.session.rollback()
        print(f"Error in process_new_format_file: {e}")
        return False, f"फाईल प्रोसेस करताना त्रुटी: {str(e)}"