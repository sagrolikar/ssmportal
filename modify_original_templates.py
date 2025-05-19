import os
import pandas as pd
import openpyxl
from openpyxl.utils.dataframe import dataframe_to_rows

def add_division_column_to_regular_fee():
    # Read the original template
    wb = openpyxl.load_workbook('static/templates/original_regular_fee.xlsx')
    ws = wb.active
    
    # Get the current header row (assuming it's row 1)
    headers = [cell.value for cell in ws[1]]
    
    # Check if we need to add tukdi column - it might exist already with a different name
    tukdi_exists = any(h and 'तुकडी' in str(h) for h in headers)
    
    if not tukdi_exists:
        # Find the position to insert - after the class/standard column (वर्ग)
        # Typically this would be after position 2 (0-based)
        insert_pos = None
        for i, header in enumerate(headers):
            if header and 'वर्ग' in str(header):
                insert_pos = i + 1
                break
        
        if insert_pos is None:
            # If can't determine position, insert after column C
            insert_pos = 3
        
        # Insert new column
        ws.insert_cols(insert_pos + 1)
        
        # Add the header
        ws.cell(row=1, column=insert_pos + 1, value="तुकडी")
        
        # Add example in first data row (row 2)
        if ws.cell(row=2, column=3).value:  # If there's data in row 2
            ws.cell(row=2, column=insert_pos + 1, value="अ")
    
    # Save with original format
    wb.save('static/templates/regular_fee_template.xlsx')
    print("Regular fee template updated with tukdi column")

def add_division_column_to_package_fee():
    # Read the original template
    wb = openpyxl.load_workbook('static/templates/original_package_fee.xlsx')
    ws = wb.active
    
    # Get the current header row (assuming it's row 1)
    headers = [cell.value for cell in ws[1]]
    
    # Check if we need to add tukdi column - it might exist already with a different name
    tukdi_exists = any(h and 'तुकडी' in str(h) for h in headers)
    
    if not tukdi_exists:
        # Find the position to insert - after the class/standard column (वर्ग)
        # Typically this would be after position 2 (0-based)
        insert_pos = None
        for i, header in enumerate(headers):
            if header and 'वर्ग' in str(header):
                insert_pos = i + 1
                break
        
        if insert_pos is None:
            # If can't determine position, insert after column C
            insert_pos = 3
        
        # Insert new column
        ws.insert_cols(insert_pos + 1)
        
        # Add the header
        ws.cell(row=1, column=insert_pos + 1, value="तुकडी")
        
        # Add example in first data row (row 2)
        if ws.cell(row=2, column=3).value:  # If there's data in row 2
            ws.cell(row=2, column=insert_pos + 1, value="ब")
    
    # Save with original format
    wb.save('static/templates/package_fee_template.xlsx')
    print("Package fee template updated with tukdi column")

if __name__ == "__main__":
    # Create templates directory if it doesn't exist
    os.makedirs('static/templates', exist_ok=True)
    
    try:
        add_division_column_to_regular_fee()
        add_division_column_to_package_fee()
        print("Both templates updated successfully")
    except Exception as e:
        print(f"Error updating templates: {e}")