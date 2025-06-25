import pandas as pd
from models import Student, db

def process_simple_excel_upload(file_path):
    """Process simple 4-column Excel upload with flexible column detection"""
    try:
        # Load Excel file
        df = pd.read_excel(file_path)
        print(f"Loaded Excel with {len(df)} rows and columns: {df.columns.tolist()}")
        
        # Get column mappings - flexible detection
        columns = df.columns.tolist()
        
        # Map columns based on position and content
        col_mapping = {}
        
        for i, col in enumerate(columns):
            col_lower = str(col).lower().strip()
            
            if i == 0 or 's.no' in col_lower or 'serial' in col_lower:
                col_mapping['sno'] = col
            elif i == 1 or 'class' in col_lower or 'standard' in col_lower or 'वर्ग' in col_lower:
                col_mapping['class'] = col
            elif i == 2 or 'division' in col_lower or 'section' in col_lower or 'तुकडी' in col_lower:
                col_mapping['division'] = col
            elif i == 3 or 'name' in col_lower or 'student' in col_lower:
                col_mapping['name'] = col
        
        print(f"Column mapping: {col_mapping}")
        
        success_count = 0
        error_count = 0
        
        # Process each row
        for index, row in df.iterrows():
            if index == 0:  # Skip header row
                continue
                
            try:
                # Extract data using mapped columns
                student_name = str(row[col_mapping.get('name', columns[3])]).strip()
                standard = str(row[col_mapping.get('class', columns[1])]).strip()
                division = str(row[col_mapping.get('division', columns[2])]).strip()
                
                # Skip empty or sample rows
                if (not student_name or 
                    student_name.lower() in ['nan', 'none', '', 'student name'] or
                    'sample' in student_name.lower()):
                    continue
                
                # Generate admission number and roll number
                last_student = Student.query.order_by(Student.id.desc()).first()
                next_id = (last_student.id + 1) if last_student else 1
                admission_number = f"ADM{next_id:03d}"
                roll_number = f"{standard}{division}{next_id:02d}"
                
                # Check if student already exists
                existing_student = Student.query.filter_by(name=student_name).first()
                if existing_student:
                    print(f"Student {student_name} already exists, skipping")
                    continue
                
                # Create new student
                new_student = Student(
                    name=student_name,
                    roll_number=roll_number,
                    standard=standard,
                    division=division,
                    admission_number=admission_number,
                    mobile_number=''  # Empty for 4-column format
                )
                
                db.session.add(new_student)
                success_count += 1
                print(f"Added student: {student_name}")
                
            except Exception as e:
                print(f"Error processing row {index}: {str(e)}")
                error_count += 1
                continue
        
        # Commit all changes
        db.session.commit()
        
        return True, f"{success_count} विद्यार्थी यशस्वीरित्या जोडले गेले"
        
    except Exception as e:
        print(f"Error in simple upload: {str(e)}")
        return False, f"फाईल प्रोसेसिंग त्रुटी: {str(e)}"