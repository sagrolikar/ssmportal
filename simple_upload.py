"""
Simple Excel upload function that only requires name, class, and division
"""
import pandas as pd
import os
from models import Student, db

def simple_regular_fee_upload(file_path):
    """
    Simple upload function for regular fee students
    Only requires: name, class/standard, division
    """
    try:
        # Read Excel file
        df = pd.read_excel(file_path)
        
        # Print column names to debug
        print(f"Excel columns found: {list(df.columns)}")
        
        # Find name column (look for various Marathi names)
        name_col = None
        for col in df.columns:
            col_str = str(col).lower()
            if any(word in col_str for word in ['नाव', 'name', 'student']):
                name_col = col
                break
        
        # Find class column
        class_col = None
        for col in df.columns:
            col_str = str(col).lower()
            if any(word in col_str for word in ['वर्ग', 'class', 'standard', 'इयत्ता']):
                class_col = col
                break
        
        # Find division column
        division_col = None
        for col in df.columns:
            col_str = str(col).lower()
            if any(word in col_str for word in ['तुकडी', 'division', 'section']):
                division_col = col
                break
        
        print(f"Found columns - Name: {name_col}, Class: {class_col}, Division: {division_col}")
        
        if not name_col:
            return {"success": False, "error": "विद्यार्थांची नावे असलेला स्तंभ आढळला नाही"}
        
        students_added = 0
        
        for index, row in df.iterrows():
            try:
                # Get student name
                name = str(row[name_col]).strip() if not pd.isna(row[name_col]) else ""
                
                # Skip empty names
                if not name or name == 'nan' or len(name) < 2:
                    continue
                
                # Get class (default to 10 if not found)
                if class_col:
                    standard = str(row[class_col]).strip() if not pd.isna(row[class_col]) else "10"
                else:
                    standard = "10"
                
                # Get division (default to अ if not found)
                if division_col:
                    division = str(row[division_col]).strip() if not pd.isna(row[division_col]) else "अ"
                else:
                    division = "अ"
                
                # Auto-generate roll number and admission number
                roll_number = str(index + 1).zfill(3)
                admission_number = f"{standard}{division}-{roll_number}"
                
                # Check if student already exists
                existing_student = Student.query.filter_by(name=name, standard=standard, division=division).first()
                
                if not existing_student:
                    # Create new student
                    new_student = Student(
                        name=name,
                        roll_number=roll_number,
                        standard=standard,
                        division=division,
                        admission_number=admission_number
                    )
                    db.session.add(new_student)
                    students_added += 1
                    print(f"Added student: {name}, Class: {standard}, Division: {division}")
                
            except Exception as e:
                print(f"Error processing row {index}: {str(e)}")
                continue
        
        # Commit all changes
        db.session.commit()
        
        return {
            "success": True,
            "message": f"यशस्वीरित्या {students_added} नवीन विद्यार्थी आयात केले."
        }
        
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": f"फाईल प्रोसेसिंग एरर: {str(e)}"}