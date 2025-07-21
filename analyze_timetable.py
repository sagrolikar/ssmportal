import pandas as pd
import openpyxl
import sys
import tempfile
import os

def process_timetable_file(file):
    """Process uploaded timetable Excel file"""
    try:
        # Save uploaded file temporarily
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, file.filename)
        file.save(temp_path)
        
        # Load and analyze the file
        wb = openpyxl.load_workbook(temp_path)
        result = {
            'filename': file.filename,
            'sheets': wb.sheetnames,
            'total_sheets': len(wb.sheetnames)
        }
        
        # Process SCHOOL sheet if exists
        if 'SCHOOL' in wb.sheetnames:
            school_sheet = wb['SCHOOL']
            result['classes_count'] = school_sheet.max_row - 1  # Exclude header
            result['total_periods'] = (school_sheet.max_row - 1) * 7 * 6  # Classes * periods * days
        else:
            result['classes_count'] = 0
            result['total_periods'] = 0
        
        # Process classteacher sheet if exists
        if 'classteacher' in wb.sheetnames:
            ct_sheet = wb['classteacher']
            result['teachers_count'] = ct_sheet.max_row - 1
        else:
            result['teachers_count'] = 0
        
        # Cleanup temporary file
        os.remove(temp_path)
        os.rmdir(temp_dir)
        
        return result
        
    except Exception as e:
        return {'error': str(e)}

def analyze_excel_file():
    file_path = "attached_assets/CLASS time table final 2024-25 (1)_1753089656145.xlsx"
    
    try:
        # Try to read with openpyxl first
        wb = openpyxl.load_workbook(file_path)
        print("Excel file loaded successfully with openpyxl")
        print("Sheet names:", wb.sheetnames)
        
        # Analyze each sheet
        for sheet_name in wb.sheetnames:
            print(f"\n--- Sheet: {sheet_name} ---")
            ws = wb[sheet_name]
            print(f"Max row: {ws.max_row}")
            print(f"Max column: {ws.max_column}")
            
            # Show first few rows of data
            print("First 5 rows of data:")
            for row in range(1, min(6, ws.max_row + 1)):
                row_data = []
                for col in range(1, min(11, ws.max_column + 1)):  # Show first 10 columns
                    cell_value = ws.cell(row=row, column=col).value
                    row_data.append(str(cell_value) if cell_value else "")
                print(f"Row {row}: {row_data}")
        
        # Try pandas approach
        print("\n--- Using Pandas ---")
        dfs = pd.read_excel(file_path, sheet_name=None)
        
        for sheet_name, df in dfs.items():
            print(f"\nSheet: {sheet_name}")
            print(f"Shape: {df.shape}")
            print("Columns:", list(df.columns))
            print("First few rows:")
            print(df.head().to_string())
            
    except Exception as e:
        print(f"Error analyzing file: {e}")

if __name__ == "__main__":
    analyze_excel_file()