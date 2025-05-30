import io
import openpyxl
from openpyxl.styles import Alignment, Font, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd
from flask import send_file
from datetime import datetime

def generate_fee_category_excel(report_type, report_data, filename, sheet_name):
    """Generate Excel file for fee category reports (regular or package)"""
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
        columns = [
            'अ.क्र.', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
            'शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प', 'विद्याव्रत', 
            'इमारत देखभाल व स्वच्छता शुल्क', 'संगणक पाचवी ते आठवी', 
            'सेमी इंग्रजी माध्यम पाचवी ते आठवी', 'सेमी इंग्रजी माध्यम नववी ते दहावी',
            'सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी', 'सरदार वस्तीगृह',
            'शैक्षणिक साहित्य शुल्क', 'अनुसया मुलींचे वस्तीगृह', 'एकूण'
        ]
        
        # Fee name to column index mapping for regular fees
        fee_column_map = {
            'शैक्षणिक शुल्क': 6,
            'गुणवत्ता विकास प्रकल्प': 6,
            'विद्याव्रत': 7,
            'इमारत देखभाल': 8,
            'स्वच्छता शुल्क': 8,
            'संगणक पाचवी ते आठवी': 9,
            'सेमी इंग्रजी माध्यम पाचवी ते आठवी': 10,
            'सेमी इंग्रजी माध्यम नववी ते दहावी': 11,
            'सरदार व अनुसया वस्तीगृह प्रवेश फी': 12,
            'सरदार वस्तीगृह': 13,
            'शैक्षणिक साहित्य शुल्क': 14,
            'अनुसया मुलींचे वस्तीगृह': 15
        }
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
    
    # Set up title
    worksheet.merge_cells('A1:Q1')
    worksheet.cell(row=1, column=1).value = title_text
    
    # Style the title
    title_cell = worksheet.cell(row=1, column=1)
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    title_cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")  # Light orange/gold color
    
    # Add date
    worksheet.merge_cells('A2:Q2')
    date_cell = worksheet.cell(row=2, column=1)
    date_cell.value = f"दिनांक: {today_date}"
    date_cell.alignment = Alignment(horizontal='right')
    date_cell.font = Font(bold=True)
    
    # Add header row with column titles
    header_row = 3
    for col_idx, column_title in enumerate(columns, start=1):
        cell = worksheet.cell(row=header_row, column=col_idx)
        cell.value = column_title
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        cell.fill = PatternFill(start_color="B8CCE4", end_color="B8CCE4", fill_type="solid")  # Light blue
        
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
        worksheet.cell(row=row_index, column=1).value = idx
        
        # Set receipt number
        if 'receipt_number' in item:
            worksheet.cell(row=row_index, column=2).value = item['receipt_number']
        
        # Set student name
        if 'student_name' in item:
            worksheet.cell(row=row_index, column=3).value = item['student_name']
        
        # Set class/standard
        if 'standard' in item:
            worksheet.cell(row=row_index, column=4).value = item['standard']
            
        # Set division
        if 'division' in item:
            worksheet.cell(row=row_index, column=5).value = item['division']
        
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
                                
                        worksheet.cell(row=row_index, column=col_idx).value = float(current_value) + float(fee_amount)
                        row_total += fee_amount
                        
                        # Update column totals
                        fee_totals[col_idx] = fee_totals.get(col_idx, 0) + fee_amount
                        break
        
        # Set row total
        last_col = len(columns)
        worksheet.cell(row=row_index, column=last_col).value = row_total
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
        cell.fill = PatternFill(start_color="F2DCDB", end_color="F2DCDB", fill_type="solid")  # Light red
        cell.border = Border(
            left=Side(style='thin'), 
            right=Side(style='thin'), 
            top=Side(style='thin'), 
            bottom=Side(style='thin')
        )
    
    # Set column widths
    for col_idx in range(1, len(columns) + 1):
        column_letter = get_column_letter(col_idx)
        if col_idx in [1, 2]:  # Sr No, Receipt No
            worksheet.column_dimensions[column_letter].width = 8
        elif col_idx == 3:  # Student Name
            worksheet.column_dimensions[column_letter].width = 25
        elif col_idx in [4, 5]:  # Class, Division
            worksheet.column_dimensions[column_letter].width = 8
        elif col_idx == 6:  # Date
            worksheet.column_dimensions[column_letter].width = 12
        else:  # Fee columns
            worksheet.column_dimensions[column_letter].width = 15
    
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