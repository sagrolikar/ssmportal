"""
New upload function to replace the existing one
"""
def process_excel_upload(df):
    """
    Process Excel file with flexible column detection
    """
    from models import Student, db
    import pandas as pd
    
    students_added = 0
    
    # Get first 3 columns or available columns
    cols = list(df.columns)
    print(f"Excel file columns: {cols}")
    
    for index, row in df.iterrows():
        try:
            # Get name from first column
            name = ""
            if len(cols) > 0:
                name = str(row[cols[0]]).strip() if not pd.isna(row[cols[0]]) else ""
            
            # Skip empty names
            if not name or name == 'nan' or len(name) < 2:
                continue
            
            # Get class from second column (default to 10)
            standard = "10"
            if len(cols) > 1:
                std_val = str(row[cols[1]]).strip() if not pd.isna(row[cols[1]]) else ""
                if std_val and std_val != 'nan':
                    standard = std_val
            
            # Get division from third column (default to अ)
            division = "अ"
            if len(cols) > 2:
                div_val = str(row[cols[2]]).strip() if not pd.isna(row[cols[2]]) else ""
                if div_val and div_val != 'nan':
                    division = div_val
            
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
                print(f"Added: {name}, Class: {standard}, Division: {division}")
        
        except Exception as e:
            print(f"Error processing row {index}: {str(e)}")
            continue
    
    return students_added