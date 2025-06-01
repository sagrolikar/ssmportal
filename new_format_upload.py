"""
Upload function for new format: S.No, Class, Division, Student Name
"""
import pandas as pd
from app import db
from models import Student
import uuid

def upload_new_format_students(file_path):
    """
    Upload students from new format Excel file
    Expected columns: S.No, Class, Division, Student Name
    """
    try:
        # Read Excel file
        df = pd.read_excel(file_path)
        print(f"Excel loaded, found {len(df)} rows")
        print(f"Columns: {list(df.columns)}")
        
        # Clean column names and find the right columns
        df.columns = df.columns.str.strip()
        
        # Map columns - handle different possible names
        column_mapping = {}
        
        for col in df.columns:
            col_lower = str(col).lower().strip()
            if 's.no' in col_lower or 'sno' in col_lower or 'sr' in col_lower:
                column_mapping['sno'] = col
            elif 'class' in col_lower or 'वर्ग' in col_lower:
                column_mapping['class'] = col
            elif 'division' in col_lower or 'तुकडी' in col_lower or 'div' in col_lower:
                column_mapping['division'] = col
            elif 'student name' in col_lower or 'name' in col_lower or 'नाव' in col_lower:
                column_mapping['name'] = col
        
        print(f"Column mapping: {column_mapping}")
        
        if 'name' not in column_mapping:
            return False, "Student name column not found"
        
        # Set default values if columns not found
        if 'class' not in column_mapping:
            df['class_temp'] = '1'  # Default class
            column_mapping['class'] = 'class_temp'
        
        if 'division' not in column_mapping:
            df['division_temp'] = 'A'  # Default division
            column_mapping['division'] = 'division_temp'
        
        students_added = 0
        
        # Process each row
        for index, row in df.iterrows():
            try:
                # Skip header row or empty rows
                if pd.isna(row[column_mapping['name']]) or str(row[column_mapping['name']]).strip() == '':
                    continue
                
                # Skip if it's a header row
                name_str = str(row[column_mapping['name']]).strip()
                if name_str.lower() in ['student name', 'नाव', 'विद्यार्थ्याचे नाव', 'name']:
                    continue
                
                # Get values
                student_name = name_str
                class_value = str(row[column_mapping['class']]).strip() if not pd.isna(row[column_mapping['class']]) else '1'
                division_value = str(row[column_mapping['division']]).strip() if not pd.isna(row[column_mapping['division']]) else 'A'
                
                # Clean class value - remove 'th', 'st', 'nd', 'rd'
                if 'th' in class_value.lower():
                    class_value = class_value.lower().replace('th', '').strip()
                elif 'st' in class_value.lower():
                    class_value = class_value.lower().replace('st', '').strip()
                elif 'nd' in class_value.lower():
                    class_value = class_value.lower().replace('nd', '').strip()
                elif 'rd' in class_value.lower():
                    class_value = class_value.lower().replace('rd', '').strip()
                
                # Ensure class is numeric
                try:
                    class_num = int(float(class_value))
                    class_value = str(class_num)
                except:
                    class_value = '1'  # Default to class 1 if can't parse
                
                # Generate admission number
                admission_number = f"{class_value}{division_value.upper()}-{str(uuid.uuid4())[:3].upper()}"
                
                # Check if student already exists
                existing_student = Student.query.filter_by(
                    name=student_name,
                    standard=class_value,
                    division=division_value.upper()
                ).first()
                
                if existing_student:
                    print(f"Student already exists: {student_name}")
                    continue
                
                # Create new student
                new_student = Student(
                    name=student_name,
                    roll_number=f"{class_value}{division_value}{str(students_added + 1).zfill(3)}",
                    standard=class_value,
                    division=division_value.upper(),
                    admission_number=admission_number,
                    mobile_number=''
                )
                
                db.session.add(new_student)
                students_added += 1
                print(f"Added student: {student_name}, Class: {class_value}, Division: {division_value}")
                
            except Exception as e:
                print(f"Error processing row {index}: {e}")
                continue
        
        # Commit all changes
        db.session.commit()
        print(f"Successfully added {students_added} students")
        
        return True, f"यशस्वीरित्या {students_added} नवीन विद्यार्थी आयात केले."
        
    except Exception as e:
        db.session.rollback()
        print(f"Error in upload_new_format_students: {e}")
        return False, f"Error: {str(e)}"