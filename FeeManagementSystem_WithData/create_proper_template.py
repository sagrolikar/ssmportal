import openpyxl
import io
from flask import send_file

def create_complete_student_template():
    """Create a complete student data template with all required columns"""
    
    # Create a new workbook and worksheet
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = "Student Data Template"
    
    # Add headers with proper formatting
    headers = ['S.No', 'Class', 'Division', 'Student Name', 'Admission Number', 'Roll Number', 'Mobile Number']
    
    for col_idx, header in enumerate(headers, start=1):
        cell = worksheet.cell(row=1, column=col_idx)
        cell.value = header
        cell.font = openpyxl.styles.Font(bold=True, size=12)
        cell.fill = openpyxl.styles.PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
        cell.alignment = openpyxl.styles.Alignment(horizontal='center', vertical='center')
        cell.border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
    
    # Add sample data rows
    sample_students = [
        [1, '6', 'A', 'Vikrant Vitthal Korewar', 'ADM001', 'ROLL001', '9876543210'],
        [2, '6', 'A', 'Sushant Madhav Shelke', 'ADM002', 'ROLL002', '9876543211'],
        [3, '6', 'A', 'Rutuja Anandrao Bhosale', 'ADM003', 'ROLL003', '9876543212'],
        [4, '7', 'B', 'Adarsh Uttam Kale', 'ADM004', 'ROLL004', '9876543213'],
        [5, '7', 'B', 'Sanjana Gajanna Garbade', 'ADM005', 'ROLL005', '9876543214']
    ]
    
    for row_idx, student_data in enumerate(sample_students, start=2):
        for col_idx, data in enumerate(student_data, start=1):
            cell = worksheet.cell(row=row_idx, column=col_idx)
            cell.value = data
            cell.border = openpyxl.styles.Border(
                left=openpyxl.styles.Side(style='thin'),
                right=openpyxl.styles.Side(style='thin'),
                top=openpyxl.styles.Side(style='thin'),
                bottom=openpyxl.styles.Side(style='thin')
            )
            if col_idx == 1:  # S.No column
                cell.alignment = openpyxl.styles.Alignment(horizontal='center')
    
    # Set column widths for better readability
    column_widths = [8, 10, 10, 25, 18, 15, 15]
    for col_idx, width in enumerate(column_widths, start=1):
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        worksheet.column_dimensions[col_letter].width = width
    
    # Add instructions in separate rows
    instruction_row = 8
    worksheet.cell(row=instruction_row, column=1, value="सूचना:")
    worksheet.cell(row=instruction_row, column=1).font = openpyxl.styles.Font(bold=True, color="FF0000")
    
    instructions = [
        "1. सर्व कॉलम भरणे आवश्यक आहे",
        "2. Admission Number unique असावा",
        "3. Mobile Number 10 अंकांचा असावा",
        "4. Sample data delete करून तुमचा data add करा"
    ]
    
    for i, instruction in enumerate(instructions, start=1):
        worksheet.cell(row=instruction_row + i, column=1, value=instruction)
        worksheet.cell(row=instruction_row + i, column=1).font = openpyxl.styles.Font(size=10, color="0000FF")
    
    return workbook

if __name__ == "__main__":
    wb = create_complete_student_template()
    wb.save("Complete_Student_Template.xlsx")
    print("Template created successfully!")