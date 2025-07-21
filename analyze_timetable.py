import pandas as pd
import openpyxl
import sys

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