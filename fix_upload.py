"""
Fix for Excel upload to handle Marathi column headers flexibly
"""

import pandas as pd
import os

def fix_regular_fee_upload():
    """Create a more flexible upload function"""
    
    # Read the uploaded file
    df = pd.read_excel('static/uploads/temp_upload.xlsx')
    
    print("Available columns:", df.columns.tolist())
    
    # Smart column detection
    name_col = None
    class_col = None
    division_col = None
    
    # Find name column
    for col in df.columns:
        col_str = str(col).strip()
        if any(word in col_str for word in ['नाव', 'name', 'विद्यार्थ']):
            name_col = col
            break
    
    # Find class column  
    for col in df.columns:
        col_str = str(col).strip()
        if any(word in col_str for word in ['वर्ग', 'class', 'इयत्ता']):
            class_col = col
            break
            
    # Find division column
    for col in df.columns:
        col_str = str(col).strip()
        if any(word in col_str for word in ['तुकडी', 'division', 'गट']):
            division_col = col
            break
    
    print(f"Detected - Name: {name_col}, Class: {class_col}, Division: {division_col}")
    
    return name_col, class_col, division_col

if __name__ == "__main__":
    fix_regular_fee_upload()