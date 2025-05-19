import os
import pandas as pd
import xlsxwriter

# Create directory for templates if it doesn't exist
os.makedirs('static/templates', exist_ok=True)

# Generate Regular Fee template with clear column headers
def generate_regular_fee_template():
    # Create a new workbook and add a worksheet
    workbook = xlsxwriter.Workbook('static/templates/regular_fee_template.xlsx')
    worksheet = workbook.add_worksheet()
    
    # Define header formats
    header_format = workbook.add_format({
        'bold': True,
        'font_size': 12,
        'bg_color': '#FF9933',  # Saffron color
        'border': 1,
        'align': 'center',
        'valign': 'vcenter'
    })
    
    # Define the column headers in Marathi
    headers = [
        'अ.क्र.',
        'विद्यार्थाचे नाव',
        'वर्ग',
        'तुकडी',
        'रोल नंबर',
        'प्रवेश क्रमांक'
    ]
    
    # Write the headers
    for col, header in enumerate(headers):
        worksheet.write(0, col, header, header_format)
        worksheet.set_column(col, col, 15)  # Set column width
    
    # Add example data in the first row
    example_data = [
        1,
        'रमेश पाटील',
        '9',
        'अ',
        '23',
        '9 अ-001'
    ]
    
    # Write example data
    for col, value in enumerate(example_data):
        worksheet.write(1, col, value)
    
    # Add title to the sheet
    title_format = workbook.add_format({
        'bold': True,
        'font_size': 14,
        'align': 'center',
        'valign': 'vcenter'
    })
    worksheet.merge_range('A1:F1', 'नियमित फी विद्यार्थी डेटा टेम्पलेट', title_format)
    
    # Add instructions row
    instruction_format = workbook.add_format({
        'italic': True,
        'font_size': 10,
        'text_wrap': True,
        'align': 'center',
        'valign': 'vcenter'
    })
    worksheet.merge_range('A2:F2', 'कृपया खालील प्रारूपात विद्यार्थी माहिती भरा. प्रत्येक विद्यार्थी माहिती एका स्वतंत्र ओळीत असावी.', instruction_format)
    
    # Shift the headers and data down to account for the title and instructions
    for row in range(2, 0, -1):
        for col in range(len(headers)):
            worksheet.write(row+2, col, worksheet.table[row][col].value)
    
    # Rewrite the headers in row 3
    for col, header in enumerate(headers):
        worksheet.write(3, col, header, header_format)
    
    # Add the example data in row 4
    for col, value in enumerate(example_data):
        worksheet.write(4, col, value)
    
    workbook.close()
    print("Regular fee template generated successfully")

# Generate Package Fee template with clear column headers
def generate_package_fee_template():
    # Create a new workbook and add a worksheet
    workbook = xlsxwriter.Workbook('static/templates/package_fee_template.xlsx')
    worksheet = workbook.add_worksheet()
    
    # Define header formats
    header_format = workbook.add_format({
        'bold': True,
        'font_size': 12,
        'bg_color': '#138808',  # Green color
        'border': 1,
        'align': 'center',
        'valign': 'vcenter'
    })
    
    # Define the column headers in Marathi
    headers = [
        'अ.क्र.',
        'विद्यार्थाचे नाव',
        'वर्ग',
        'तुकडी',
        'रोल नंबर',
        'प्रवेश क्रमांक'
    ]
    
    # Write the headers
    for col, header in enumerate(headers):
        worksheet.write(0, col, header, header_format)
        worksheet.set_column(col, col, 15)  # Set column width
    
    # Add example data in the first row
    example_data = [
        1,
        'अनिल जाधव',
        '10',
        'ब',
        '15',
        '10 ब-002'
    ]
    
    # Write example data
    for col, value in enumerate(example_data):
        worksheet.write(1, col, value)
    
    # Add title to the sheet
    title_format = workbook.add_format({
        'bold': True,
        'font_size': 14,
        'align': 'center',
        'valign': 'vcenter'
    })
    worksheet.merge_range('A1:F1', 'पॅकेज फी विद्यार्थी डेटा टेम्पलेट', title_format)
    
    # Add instructions row
    instruction_format = workbook.add_format({
        'italic': True,
        'font_size': 10,
        'text_wrap': True,
        'align': 'center',
        'valign': 'vcenter'
    })
    worksheet.merge_range('A2:F2', 'कृपया खालील प्रारूपात विद्यार्थी माहिती भरा. प्रत्येक विद्यार्थी माहिती एका स्वतंत्र ओळीत असावी.', instruction_format)
    
    # Shift the headers and data down to account for the title and instructions
    for row in range(2, 0, -1):
        for col in range(len(headers)):
            worksheet.write(row+2, col, worksheet.table[row][col].value)
    
    # Rewrite the headers in row 3
    for col, header in enumerate(headers):
        worksheet.write(3, col, header, header_format)
    
    # Add the example data in row 4
    for col, value in enumerate(example_data):
        worksheet.write(4, col, value)
    
    workbook.close()
    print("Package fee template generated successfully")

# Generate both templates
if __name__ == "__main__":
    try:
        generate_regular_fee_template()
        generate_package_fee_template()
        print("Both templates generated successfully")
    except Exception as e:
        print(f"Error generating templates: {e}")