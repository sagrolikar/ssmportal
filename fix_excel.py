import io
import openpyxl
from openpyxl.styles import Alignment, Font, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd
from flask import send_file
from datetime import datetime

def generate_fee_category_excel(report_type, report_data, filename, sheet_name):
    """Generate Excel file for fee category reports (regular or package) with dynamic fee columns"""
    # Import here to avoid circular imports
    from models import FeeType
    
    # Create a new workbook
    output = io.BytesIO()
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    
    # Get current date for report title
    today_date = datetime.now().strftime('%d-%m-%Y')
    
    # Define columns based on report type
    if report_type == 'regular-fee':
        title_text = 'नियमित फी दैनिक अहवाल'
        
        # Get dynamic fee types from database
        regular_fee_types = FeeType.query.filter_by(category="नियमित फी").order_by(FeeType.name).all()
        
        # Build dynamic columns with actual fee types from database
        base_columns = ['अ.क्र.', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक']
        fee_columns = [fee_type.name for fee_type in regular_fee_types]
        columns = base_columns + fee_columns + ['एकूण']
        
        print(f"Dynamic columns for regular fee Excel: {columns}")
        
        # Create dynamic fee name to column index mapping
        fee_column_map = {}
        for idx, fee_type in enumerate(regular_fee_types):
            fee_column_map[fee_type.name] = 6 + idx  # Start from column 6 (after basic info columns)
    else:  # package-fee
        title_text = 'पॅकेज फी अहवाल'
        columns = [
            'अ.क्र.', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
            'स्पोकन इंग्लिश', 'संगणक कोर्सेस', 'अटल कोर्सेस', 
            'तंत्र 6 वी 7 वी V1', 'तंत्र 8 वी ते 10 वी V1, V3', 
            'चित्रकला शिल्प', 'संगीत गायन वादन नृत्य', 
            'एकलव्य क्रीडा प्रबोधिनी, जलतरणी का अश्वारोहण', 'एकूण'
        ]
        
        # Fee name to column index mapping for package fees
        fee_column_map = {
            'स्पोकन इंग्लिश': 6,
            'संगणक कोर्सेस': 7,
            'अटल कोर्सेस': 8, 
            'तंत्र 6 वी 7 वी V1': 9,
            'तंत्र 8 वी ते 10 वी V1, V3': 10,
            'चित्रकला शिल्प': 11,
            'संगीत गायन वादन नृत्य': 12,
            'एकलव्य क्रीडा प्रबोधिनी': 13,
            'जलतरणी का अश्वारोहण': 13
        }
    
    # Set up title - merge across all columns dynamically
    last_col_letter = get_column_letter(len(columns))
    worksheet.merge_cells(f'A1:{last_col_letter}1')
    worksheet.cell(row=1, column=1).value = title_text
    
    # Style the title with smaller font and grey background
    title_cell = worksheet.cell(row=1, column=1)
    title_cell.font = Font(bold=True, size=11, name='Arial')  # Smaller font
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    title_cell.fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")  # Light grey for B&W printing
    
    # Add date
    worksheet.merge_cells(f'A2:{last_col_letter}2')
    date_cell = worksheet.cell(row=2, column=1)
    date_cell.value = f"दिनांक: {today_date}"
    date_cell.alignment = Alignment(horizontal='right')
    date_cell.font = Font(bold=True, size=9, name='Arial')  # Smaller font
    
    # Add header row with column titles
    header_row = 3
    for col_idx, column_title in enumerate(columns, start=1):
        cell = worksheet.cell(row=header_row, column=col_idx)
        cell.value = column_title
        cell.font = Font(bold=True, size=8, name='Arial')  # Smaller font for headers
        cell.alignment = Alignment(horizontal='center', wrap_text=True, vertical='center')
        cell.fill = PatternFill(start_color="E5E5E5", end_color="E5E5E5", fill_type="solid")  # Light grey for B&W printing
        
        # Add thin borders to all cells
        thin_border = Border(
            left=Side(style='thin'), 
            right=Side(style='thin'), 
            top=Side(style='thin'), 
            bottom=Side(style='thin')
        )
        cell.border = thin_border
    
    # Process the report data
    row_index = header_row + 1
    total_amount = 0
    
    # Initialize fee column totals
    fee_totals = {}
    for col_idx in range(6, len(columns)):  # Start from fee columns
        fee_totals[col_idx] = 0
        
    # Fill data rows
    for idx, item in enumerate(report_data, start=1):
        # Set serial number
        cell = worksheet.cell(row=row_index, column=1)
        cell.value = idx
        cell.font = Font(size=8, name='Arial')  # Smaller font for data
        
        # Set receipt number
        if 'receipt_number' in item:
            cell = worksheet.cell(row=row_index, column=2)
            cell.value = item['receipt_number']
            cell.font = Font(size=8, name='Arial')
        
        # Set student name
        if 'student_name' in item:
            cell = worksheet.cell(row=row_index, column=3)
            cell.value = item['student_name']
            cell.font = Font(size=8, name='Arial')
        
        # Set class/standard
        if 'standard' in item:
            cell = worksheet.cell(row=row_index, column=4)
            cell.value = item['standard']
            cell.font = Font(size=8, name='Arial')
            
        # Set division
        if 'division' in item:
            cell = worksheet.cell(row=row_index, column=5)
            cell.value = item['division']
            cell.font = Font(size=8, name='Arial')
        
        # Set date
        if 'date' in item:
            date_str = item['date']
            # Handle the case where 'date' is already a string
            if isinstance(date_str, datetime):
                date_str = date_str.strftime('%d-%m-%Y')
            # Ensure the date is stored as text (string) not as number
            date_cell = worksheet.cell(row=row_index, column=6)
            # Add an apostrophe prefix to force text format in Excel
            date_cell.value = "'" + str(date_str)
            date_cell.data_type = 's'  # Force as string/text
            date_cell.font = Font(size=8, name='Arial')
        
        # Initialize row total
        row_total = 0
        
        # Process fee details
        if 'fees' in item:
            for fee in item['fees']:
                fee_name = fee.get('name', '')
                fee_amount = float(fee.get('amount', 0))
                
                # Handle combined fee names (like "शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प")
                for key in fee_column_map:
                    if key in fee_name:
                        col_idx = fee_column_map[key]
                        current_value = worksheet.cell(row=row_index, column=col_idx).value
                        # Ensure value is a float for calculation
                        if current_value is None or current_value == '':
                            current_value = 0.0
                        else:
                            # If it's a string, convert to float
                            try:
                                current_value = float(current_value)
                            except (ValueError, TypeError):
                                current_value = 0.0
                                
                        cell = worksheet.cell(row=row_index, column=col_idx)
                        cell.value = float(current_value) + float(fee_amount)
                        cell.font = Font(size=8, name='Arial')
                        row_total += fee_amount
                        
                        # Update column totals
                        fee_totals[col_idx] = fee_totals.get(col_idx, 0) + fee_amount
                        break
        
        # Set row total
        last_col = len(columns)
        total_cell = worksheet.cell(row=row_index, column=last_col)
        total_cell.value = row_total
        total_cell.font = Font(size=8, name='Arial', bold=True)
        total_amount += row_total
        
        row_index += 1
    
    # Add a summary/total row
    summary_row = row_index + 1
    worksheet.cell(row=summary_row, column=1).value = "एकूण"
    worksheet.cell(row=summary_row, column=1).font = Font(bold=True)
    
    # Add column totals
    for col_idx, total in fee_totals.items():
        if col_idx < len(columns):
            worksheet.cell(row=summary_row, column=col_idx).value = total
            worksheet.cell(row=summary_row, column=col_idx).font = Font(bold=True)
    
    # Add grand total
    worksheet.cell(row=summary_row, column=len(columns)).value = total_amount
    worksheet.cell(row=summary_row, column=len(columns)).font = Font(bold=True)
    
    # Style the summary row
    for col_idx in range(1, len(columns) + 1):
        cell = worksheet.cell(row=summary_row, column=col_idx)
        cell.fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")  # Light grey for B&W printing
        cell.font = Font(bold=True, size=9, name='Arial')  # Bold and slightly larger for totals
        cell.border = Border(
            left=Side(style='thin'), 
            right=Side(style='thin'), 
            top=Side(style='thin'), 
            bottom=Side(style='thin')
        )
    
    # Set optimized column widths for A4 fit
    for col_idx in range(1, len(columns) + 1):
        column_letter = get_column_letter(col_idx)
        if col_idx == 1:  # Sr No
            worksheet.column_dimensions[column_letter].width = 4
        elif col_idx == 2:  # Receipt No
            worksheet.column_dimensions[column_letter].width = 8
        elif col_idx == 3:  # Student Name
            worksheet.column_dimensions[column_letter].width = 20
        elif col_idx in [4, 5]:  # Class, Division
            worksheet.column_dimensions[column_letter].width = 6
        elif col_idx == 6:  # Date
            worksheet.column_dimensions[column_letter].width = 8
        else:  # Fee columns - smaller width to fit more columns
            worksheet.column_dimensions[column_letter].width = 8
    
    # Set up for printing
    worksheet.page_setup.orientation = worksheet.ORIENTATION_LANDSCAPE
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A4
    worksheet.page_setup.fitToPage = True
    worksheet.page_setup.fitToHeight = 0
    worksheet.page_setup.fitToWidth = 1
    
    # Apply borders to all data cells
    thin_border = Border(
        left=Side(style='thin'), 
        right=Side(style='thin'), 
        top=Side(style='thin'), 
        bottom=Side(style='thin')
    )
    
    for row in range(header_row, row_index):
        for col in range(1, len(columns) + 1):
            cell = worksheet.cell(row=row, column=col)
            cell.border = thin_border
            if col > 6:  # For amount columns
                cell.alignment = Alignment(horizontal='right')
    
    # Apply additional formatting for number columns
    for row in range(header_row + 1, row_index):
        for col in range(7, len(columns) + 1):  # Fee amount columns
            cell = worksheet.cell(row=row, column=col)
            if cell.value is not None and cell.value != 0:
                cell.number_format = '0.00'
    
    # Save to output
    workbook.save(output)
    output.seek(0)
    
    # Return the file
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )