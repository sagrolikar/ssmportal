"""
Create new template format as per user requirement
Format: S.No, Class, Division, Student Name
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os

def create_new_regular_fee_template():
    """Create new regular fee template with exact format user wants"""
    
    # Create workbook and worksheet
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Regular Fee Template"
    
    # Set column widths
    ws.column_dimensions['A'].width = 8   # S.No
    ws.column_dimensions['B'].width = 8   # Class
    ws.column_dimensions['C'].width = 12  # Division
    ws.column_dimensions['D'].width = 30  # Student Name
    
    # Header style
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="FF9933", end_color="FF9933", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Create headers
    headers = ["S.No", "Class", "Division", "Student Name"]
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
    
    # Add sample data row
    sample_data = [1, "5th", "A", "Vikrant Vitthal Korewar"]
    for col, value in enumerate(sample_data, 1):
        cell = ws.cell(row=2, column=col)
        cell.value = value
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="center" if col <= 3 else "left", vertical="center")
    
    # Add instruction row
    instruction_data = [2, "5th", "A", "अधिक विद्यार्थी येथे जोडा..."]
    for col, value in enumerate(instruction_data, 1):
        cell = ws.cell(row=3, column=col)
        cell.value = value
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="center" if col <= 3 else "left", vertical="center")
        if col == 4:
            cell.font = Font(italic=True, color="666666")
    
    # Set page setup
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    
    # Save the file
    template_path = "static/templates/new_regular_fee_template.xlsx"
    os.makedirs(os.path.dirname(template_path), exist_ok=True)
    wb.save(template_path)
    
    print(f"New regular fee template created: {template_path}")
    return template_path

if __name__ == "__main__":
    create_new_regular_fee_template()