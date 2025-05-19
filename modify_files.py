import pandas as pd
import os
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side

# Create uploads directory if needed
os.makedirs('static/uploads', exist_ok=True)

def modify_template_with_division():
    # Load original file
    wb = openpyxl.load_workbook('attached_assets/niyamit fee uplode format.xlsx')
    ws = wb.active
    
    # Find वर्ग column position (typically column 4)
    varg_col = None
    for i, cell in enumerate(ws[1]):
        if cell.value and 'वर्ग' in str(cell.value):
            varg_col = i + 1
            break
    
    if varg_col:
        # Insert तुकडी column after वर्ग
        ws.insert_cols(varg_col + 1)
        
        # Add तुकडी header with styling
        cell = ws.cell(row=1, column=varg_col + 1, value='तुकडी')
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Add a border to the तुकडी header
        thin_border = Border(left=Side(style='thin'), 
                              right=Side(style='thin'), 
                              top=Side(style='thin'), 
                              bottom=Side(style='thin'))
        cell.border = thin_border
        
        # Save the modified file
        wb.save('static/templates/regular_fee_template.xlsx')
        print("Added तुकडी column to regular fee template")
    else:
        print("वर्ग column not found")

def modify_package_template_with_division():
    # Load original file
    wb = openpyxl.load_workbook('attached_assets/pakege fee uplode format.xlsx')
    ws = wb.active
    
    # Find वर्ग column position (typically column 4)
    varg_col = None
    for i, cell in enumerate(ws[1]):
        if cell.value and 'वर्ग' in str(cell.value):
            varg_col = i + 1
            break
    
    if varg_col:
        # Insert तुकडी column after वर्ग
        ws.insert_cols(varg_col + 1)
        
        # Add तुकडी header with styling
        cell = ws.cell(row=1, column=varg_col + 1, value='तुकडी')
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Add a border to the तुकडी header
        thin_border = Border(left=Side(style='thin'), 
                              right=Side(style='thin'), 
                              top=Side(style='thin'), 
                              bottom=Side(style='thin'))
        cell.border = thin_border
        
        # Save the modified file
        wb.save('static/templates/package_fee_template.xlsx')
        print("Added तुकडी column to package fee template")
    else:
        print("वर्ग column not found")

if __name__ == "__main__":
    try:
        modify_template_with_division()
        modify_package_template_with_division()
        print("Successfully updated templates with तुकडी column")
    except Exception as e:
        print(f"Error: {e}")