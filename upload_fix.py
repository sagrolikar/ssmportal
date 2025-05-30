"""
Temporary fix for upload function - replace the existing upload function
"""

# Create a new upload function that handles Marathi headers flexibly
upload_function_code = '''
@app.route('/upload/regular_fee', methods=['POST'])
@login_required
def upload_regular_fee():
    """Upload regular fee data from Excel - flexible format support"""
    print("Regular fee upload function called")
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'फाईल आढळली नाही'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'फाईल निवडली नाही'}), 400
    
    if not file.filename.endswith('.xlsx'):
        return jsonify({'success': False, 'error': 'फक्त Excel (.xlsx) फाईल स्वीकारली जाईल'}), 400
    
    try:
        # Save file temporarily
        temp_file_path = os.path.join('static', 'uploads', 'temp_upload.xlsx')
        file.save(temp_file_path)
        
        # Load Excel file
        df = pd.read_excel(temp_file_path)
        print(f"Excel loaded, found {len(df)} rows")
        print("Available columns:", df.columns.tolist())
        
        # Smart column detection
        name_col = None
        class_col = None
        division_col = None
        
        # Find columns by content pattern matching
        for col in df.columns:
            col_str = str(col).strip()
            if any(word in col_str for word in ['नाव', 'Name', 'विद्यार्थ']):
                name_col = col
            elif any(word in col_str for word in ['वर्ग', 'Class', 'इयत्ता']):
                class_col = col
            elif any(word in col_str for word in ['तुकडी', 'Division', 'गट']):
                division_col = col
        
        print(f"Detected columns - Name: {name_col}, Class: {class_col}, Division: {division_col}")
        
        if not name_col:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            return jsonify({'success': False, 'error': 'विद्यार्थांची नावे असलेला स्तंभ आढळला नाही'}), 400
        
        # Process students
        students_added = 0
        for index, row in df.iterrows():
            try:
                name = str(row[name_col]).strip() if not pd.isna(row[name_col]) else ""
                if not name or name == 'nan' or len(name) < 2:
                    continue
                
                standard = str(row[class_col]).strip() if class_col and not pd.isna(row[class_col]) else "10"
                division = str(row[division_col]).strip() if division_col and not pd.isna(row[division_col]) else "अ"
                roll_number = str(index + 1).zfill(3)
                admission_number = f"{standard}{division}-{roll_number}"
                
                existing_student = Student.query.filter_by(admission_number=admission_number).first()
                if not existing_student:
                    new_student = Student(
                        name=name,
                        roll_number=roll_number,
                        standard=standard,
                        division=division,
                        admission_number=admission_number
                    )
                    db.session.add(new_student)
                    students_added += 1
                    print(f"Added: {name}, {standard}{division}")
            
            except Exception as row_error:
                print(f"Error in row {index}: {str(row_error)}")
                continue
        
        db.session.commit()
        
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        return jsonify({
            'success': True, 
            'message': f'{students_added} विद्यार्थी यशस्वीरित्या जोडले गेले'
        })
        
    except Exception as e:
        db.session.rollback()
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return jsonify({'success': False, 'error': f'फाईल प्रक्रिया करताना त्रुटी आली: {str(e)}'}), 500
'''

print("New upload function created")
print(upload_function_code)