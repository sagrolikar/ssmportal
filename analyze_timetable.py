import pandas as pd
import openpyxl
import sys
import tempfile
import os

def process_timetable_file(file):
    """Process uploaded timetable Excel file and analyze teacher workload"""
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
            'total_sheets': len(wb.sheetnames),
            'teacher_analysis': {},
            'classes_count': 0,
            'teachers_count': 0,
            'total_periods': 0
        }
        
        # Analyze teacher workload from SCHOOL sheet
        teacher_workload = {}
        
        if 'SCHOOL' in wb.sheetnames:
            school_sheet = wb['SCHOOL']
            result['classes_count'] = school_sheet.max_row - 1
            
            # Extract teacher names and count their periods
            for row in range(2, school_sheet.max_row + 1):  # Skip header
                for col in range(1, school_sheet.max_column + 1):
                    cell_value = school_sheet.cell(row=row, column=col).value
                    if cell_value and isinstance(cell_value, str):
                        # Check if this looks like a teacher name (contains श्री/श्रीमती)
                        if 'श्री' in cell_value or 'प्रा.' in cell_value:
                            teacher_name = cell_value.strip()
                            if teacher_name in teacher_workload:
                                teacher_workload[teacher_name] += 1
                            else:
                                teacher_workload[teacher_name] = 1
        
        # Process classteacher sheet for additional teacher info
        if 'classteacher' in wb.sheetnames:
            ct_sheet = wb['classteacher']
            result['teachers_count'] = ct_sheet.max_row - 1
        
        # Categorize teachers by workload
        heavy_workload = {}  # More than 5 periods
        light_workload = {}  # Less than 5 periods
        available_teachers = {}  # Teachers with less than 5 periods
        
        for teacher, periods in teacher_workload.items():
            if periods > 5:
                heavy_workload[teacher] = periods
            else:
                light_workload[teacher] = periods
                available_teachers[teacher] = 5 - periods  # Available periods
        
        result['teacher_analysis'] = {
            'all_teachers': teacher_workload,
            'heavy_workload': heavy_workload,
            'light_workload': light_workload,
            'available_teachers': available_teachers,
            'total_teachers': len(teacher_workload)
        }
        
        result['total_periods'] = sum(teacher_workload.values())
        
        # Cleanup temporary file
        os.remove(temp_path)
        os.rmdir(temp_dir)
        
        return result
        
    except Exception as e:
        return {'error': str(e)}

def get_substitute_plan(absent_teachers, uploaded_timetable_data):
    """Generate substitute teacher plan based on workload analysis"""
    try:
        if not uploaded_timetable_data or 'teacher_analysis' not in uploaded_timetable_data:
            return {'error': 'वेळापत्रक data उपलब्ध नाही. पहिले Excel upload करा.'}
        
        teacher_analysis = uploaded_timetable_data['teacher_analysis']
        available_teachers = teacher_analysis.get('available_teachers', {})
        
        substitute_plan = []
        
        for absent_teacher in absent_teachers:
            # Find absent teacher's periods
            absent_periods = teacher_analysis['all_teachers'].get(absent_teacher, 0)
            
            if absent_periods == 0:
                continue
            
            # Distribute periods to available teachers
            periods_to_assign = absent_periods
            assignments = []
            
            # Sort available teachers by availability (most available first)
            sorted_available = sorted(available_teachers.items(), key=lambda x: x[1], reverse=True)
            
            for avail_teacher, avail_periods in sorted_available:
                if periods_to_assign <= 0:
                    break
                
                # Assign periods (max 2 extra per teacher to avoid overload)
                can_assign = min(avail_periods, periods_to_assign, 2)
                
                if can_assign > 0:
                    assignments.append({
                        'substitute_teacher': avail_teacher,
                        'periods_assigned': can_assign,
                        'previous_periods': teacher_analysis['all_teachers'].get(avail_teacher, 0),
                        'new_total': teacher_analysis['all_teachers'].get(avail_teacher, 0) + can_assign
                    })
                    
                    # Update availability
                    available_teachers[avail_teacher] -= can_assign
                    periods_to_assign -= can_assign
            
            substitute_plan.append({
                'absent_teacher': absent_teacher,
                'absent_periods': absent_periods,
                'assignments': assignments,
                'unassigned_periods': periods_to_assign
            })
        
        return {
            'success': True,
            'substitute_plan': substitute_plan,
            'available_teachers_remaining': available_teachers
        }
        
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