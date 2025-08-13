#!/usr/bin/env python3
"""
School Report System - Dedicated Educational Analytics
Integrated with organizational website for शिक्षण विभाग
"""

import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import json
import pandas as pd
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

# Database setup for accessing teacher data
db = SQLAlchemy(model_class=Base)

# School Report App
school_app = Flask(__name__)
school_app.secret_key = os.environ.get("SESSION_SECRET", "school_report_secret_key")

# Database configuration
school_app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
school_app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
db.init_app(school_app)

# Teacher Login model (same as in main organization_app.py)
class TeacherLogin(db.Model):
    __tablename__ = 'teacher_logins'
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.String(100), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    class_assigned = db.Column(db.String(50), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(100), default='सर्वसाधारण')
    mobile = db.Column(db.String(15))
    status = db.Column(db.String(20), default='Active')
    department = db.Column(db.String(50), default='SCSHS')
    created_date = db.Column(db.DateTime, default=datetime.now)
    created_by = db.Column(db.String(50), default='admin')
    is_active = db.Column(db.Boolean, default=True)

# Sample school data - Extended for better testing
SCHOOL_DATA = {
    'students': [
        # 6th Class A Students
        {'id': 1, 'name': 'राहुल शर्मा', 'class': '6th', 'division': 'A', 'roll_no': '001', 'marks': {'मराठी': 85, 'गणित': 92, 'विज्ञान': 88, 'इंग्रजी': 76}},
        {'id': 2, 'name': 'प्रिया पाटील', 'class': '6th', 'division': 'A', 'roll_no': '002', 'marks': {'मराठी': 90, 'गणित': 85, 'विज्ञान': 93, 'इंग्रजी': 89}},
        {'id': 3, 'name': 'अर्जुन देसाई', 'class': '6th', 'division': 'A', 'roll_no': '003', 'marks': {'मराठी': 78, 'गणित': 82, 'विज्ञान': 76, 'इंग्रजी': 84}},
        
        # 6th Class B Students  
        {'id': 4, 'name': 'सुनीता कुमार', 'class': '6th', 'division': 'B', 'roll_no': '004', 'marks': {'मराठी': 95, 'गणित': 88, 'विज्ञान': 91, 'इंग्रजी': 87}},
        {'id': 5, 'name': 'विकास जोशी', 'class': '6th', 'division': 'B', 'roll_no': '005', 'marks': {'मराठी': 72, 'गणित': 75, 'विज्ञान': 79, 'इंग्रजी': 73}},
        
        # 8th Class Students
        {'id': 6, 'name': 'अनिता शिंदे', 'class': '8th', 'division': 'A', 'roll_no': '006', 'marks': {'मराठी': 88, 'गणित': 90, 'विज्ञान': 85, 'इंग्रजी': 82}},
        {'id': 7, 'name': 'रोहित मेहता', 'class': '8th', 'division': 'A', 'roll_no': '007', 'marks': {'मराठी': 76, 'गणित': 78, 'विज्ञान': 80, 'इंग्रजी': 75}},
        
        # 9th Class Students
        {'id': 8, 'name': 'मीरा खान', 'class': '9th', 'division': 'A', 'roll_no': '008', 'marks': {'मराठी': 92, 'गणित': 89, 'विज्ञान': 94, 'इंग्रजी': 86}},
        
        # 10th Class Students
        {'id': 9, 'name': 'संजय राव', 'class': '10th', 'division': 'A', 'roll_no': '009', 'marks': {'मराठी': 85, 'गणित': 92, 'विज्ञान': 88, 'इंग्रजी': 76}},
        {'id': 10, 'name': 'कविता लोखंडे', 'class': '10th', 'division': 'B', 'roll_no': '010', 'marks': {'मराठी': 90, 'गणित': 85, 'विज्ञान': 93, 'इंग्रजी': 89}},
    ],
    'classes': ['6th', '7th', '8th', '9th', '10th', '11th', '12th'],
    'divisions': ['A', 'B', 'C'],
    'subjects': ['मराठी', 'गणित', 'विज्ञान', 'इंग्रजी', 'समाजशास्त्र', 'इतिहास']
}

ATTENDANCE_DATA = [
    {'student_id': 1, 'date': '2025-01-01', 'status': 'Present', 'class': '10'},
    {'student_id': 2, 'date': '2025-01-01', 'status': 'Present', 'class': '10'},
    {'student_id': 3, 'date': '2025-01-01', 'status': 'Absent', 'class': '9'},
    {'student_id': 4, 'date': '2025-01-01', 'status': 'Present', 'class': '11'},
    {'student_id': 5, 'date': '2025-01-01', 'status': 'Present', 'class': '8'},
]

@school_app.route('/')
def index():
    """School Report Dashboard"""
    # Calculate statistics
    total_students = len(SCHOOL_DATA['students'])
    total_classes = len(SCHOOL_DATA['classes'])
    
    # Calculate average marks
    all_marks = []
    for student in SCHOOL_DATA['students']:
        marks = list(student['marks'].values())
        all_marks.extend(marks)
    
    avg_performance = sum(all_marks) / len(all_marks) if all_marks else 0
    
    # Attendance percentage
    present_count = sum(1 for record in ATTENDANCE_DATA if record['status'] == 'Present')
    attendance_percentage = (present_count / len(ATTENDANCE_DATA)) * 100 if ATTENDANCE_DATA else 0
    
    # Get currently logged-in teacher names
    logged_in_teachers = get_logged_in_teachers()
    
    return render_template('school_report_dashboard.html',
                         total_students=total_students,
                         total_classes=total_classes,
                         avg_performance=round(avg_performance, 2),
                         attendance_percentage=round(attendance_percentage, 2),
                         logged_in_teachers=logged_in_teachers)

def get_logged_in_teachers():
    """Get list of currently logged-in teachers from active sessions"""
    try:
        logged_teachers = []
        
        # Check if current user is a teacher in this session
        current_teacher = session.get('teacher_name')
        if current_teacher:
            logged_teachers.append(current_teacher)
        
        # In a real application, you would query a sessions table or Redis store
        # For now, we'll show current session teacher only
        return logged_teachers
            
    except Exception as e:
        print(f"Error getting logged-in teachers: {e}")
        return []

@school_app.route('/teacher-login', methods=['GET', 'POST'])
def teacher_login():
    """Handle teacher login for School Report System"""
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        try:
            # Check master admin first
            if username == '2554' and password == '2554':
                session['teacher_name'] = 'Master Admin'
                session['teacher_username'] = '2554'
                session['login_time'] = datetime.now().isoformat()
                return jsonify({
                    'success': True,
                    'teacher': {
                        'name': 'Master Admin',
                        'username': '2554'
                    }
                })
            
            # Check database for teacher
            teacher = TeacherLogin.query.filter_by(
                username=username, 
                password=password, 
                is_active=True
            ).first()
            
            if teacher:
                session['teacher_name'] = teacher.name
                session['teacher_username'] = teacher.username
                session['teacher_class'] = teacher.class_assigned
                session['login_time'] = datetime.now().isoformat()
                
                return jsonify({
                    'success': True,
                    'teacher': {
                        'name': teacher.name,
                        'username': teacher.username,
                        'class': teacher.class_assigned
                    }
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'चुकीची Username किंवा Password'
                })
                
        except Exception as e:
            print(f"Teacher login error: {e}")
            return jsonify({
                'success': False,
                'message': 'Database connection समस्या'
            })
    
    return render_template('teacher_login.html')

@school_app.route('/teacher-logout')
def teacher_logout():
    """Logout teacher from School Report System"""
    session.pop('teacher_name', None)
    session.pop('teacher_username', None)
    session.pop('teacher_class', None)
    session.pop('login_time', None)
    return redirect('/')

@school_app.route('/students')
def students():
    """Student Performance Report - Class-based Access Control"""
    # Check if teacher is logged in
    teacher_class = session.get('teacher_class')
    teacher_name = session.get('teacher_name')
    
    if not teacher_name:
        flash('कृपया आधी शिक्षक Login करा', 'warning')
        return redirect('/teacher-login')
    
    # Filter students based on teacher's assigned class
    if teacher_name == 'Master Admin':
        # Master admin sees all students
        filtered_students = SCHOOL_DATA['students']
        available_classes = SCHOOL_DATA['classes']
    else:
        # Regular teacher sees only their class students
        # Match both class and division (e.g., "6th A" matches class="6th" and division="A")
        if teacher_class and ' ' in teacher_class:
            class_name, division = teacher_class.split(' ', 1)
            filtered_students = [
                student for student in SCHOOL_DATA['students'] 
                if student['class'] == class_name and student['division'] == division
            ]
        else:
            # If teacher_class doesn't have division, show all divisions of that class
            filtered_students = [
                student for student in SCHOOL_DATA['students'] 
                if student['class'] == teacher_class
            ]
        available_classes = [teacher_class] if teacher_class else []
    
    return render_template('school_students_report.html', 
                         students=filtered_students,
                         classes=available_classes,
                         teacher_class=teacher_class,
                         teacher_name=teacher_name)

@school_app.route('/class-analysis')
def class_analysis():
    """Class-wise Performance Analysis - Class-based Access Control"""
    teacher_class = session.get('teacher_class')
    teacher_name = session.get('teacher_name')
    
    if not teacher_name:
        flash('कृपया आधी शिक्षक Login करा', 'warning')
        return redirect('/teacher-login')
    
    # Filter students based on teacher's assigned class
    if teacher_name == 'Master Admin':
        # Master admin sees all classes
        students_to_analyze = SCHOOL_DATA['students']
    else:
        # Regular teacher sees only their class
        students_to_analyze = [
            student for student in SCHOOL_DATA['students'] 
            if student['class'] == teacher_class
        ]
    
    # Group students by class
    class_data = {}
    for student in students_to_analyze:
        class_name = student['class']
        if class_name not in class_data:
            class_data[class_name] = {'students': [], 'avg_marks': 0}
        
        # Calculate student average
        marks = list(student['marks'].values())
        student_avg = sum(marks) / len(marks) if marks else 0
        student['average'] = round(student_avg, 2)
        class_data[class_name]['students'].append(student)
    
    # Calculate class averages
    for class_name, data in class_data.items():
        if data['students']:
            class_avg = sum(s['average'] for s in data['students']) / len(data['students'])
            data['avg_marks'] = round(class_avg, 2)
            data['student_count'] = len(data['students'])
    
    return render_template('school_class_analysis.html', 
                         class_data=class_data,
                         teacher_class=teacher_class,
                         teacher_name=teacher_name)

@school_app.route('/subject-wise')
def subject_wise():
    """Subject-wise Performance Report"""
    subject_analysis = {}
    
    # Calculate subject-wise averages
    for subject in SCHOOL_DATA['subjects']:
        marks = []
        for student in SCHOOL_DATA['students']:
            if subject in student['marks']:
                marks.append(student['marks'][subject])
        
        if marks:
            subject_analysis[subject] = {
                'average': round(sum(marks) / len(marks), 2),
                'highest': max(marks),
                'lowest': min(marks),
                'total_students': len(marks)
            }
    
    return render_template('school_subject_analysis.html', 
                         subject_analysis=subject_analysis)

@school_app.route('/attendance')
def attendance():
    """Attendance Analysis"""
    # Group attendance by class
    attendance_by_class = {}
    for record in ATTENDANCE_DATA:
        class_name = record['class']
        if class_name not in attendance_by_class:
            attendance_by_class[class_name] = {'present': 0, 'absent': 0, 'total': 0}
        
        attendance_by_class[class_name]['total'] += 1
        if record['status'] == 'Present':
            attendance_by_class[class_name]['present'] += 1
        else:
            attendance_by_class[class_name]['absent'] += 1
    
    # Calculate percentages
    for class_name, data in attendance_by_class.items():
        if data['total'] > 0:
            data['percentage'] = round((data['present'] / data['total']) * 100, 2)
    
    return render_template('school_attendance_report.html', 
                         attendance_data=attendance_by_class)

@school_app.route('/export/<report_type>')
def export_report(report_type):
    """Export reports to Excel"""
    try:
        if report_type == 'students':
            # Create student performance Excel
            data = []
            for student in SCHOOL_DATA['students']:
                row = {
                    'नाव': student['name'],
                    'वर्ग': student['class'],
                    'विभाग': student['division'],
                    'अनुक्रमांक': student['roll_no']
                }
                row.update(student['marks'])
                # Calculate average
                marks = list(student['marks'].values())
                row['सरासरी'] = round(sum(marks) / len(marks), 2) if marks else 0
                data.append(row)
            
            df = pd.DataFrame(data)
            
        elif report_type == 'class':
            # Create class-wise analysis Excel
            data = []
            class_data = {}
            for student in SCHOOL_DATA['students']:
                class_name = student['class']
                if class_name not in class_data:
                    class_data[class_name] = []
                marks = list(student['marks'].values())
                avg = sum(marks) / len(marks) if marks else 0
                class_data[class_name].append(avg)
            
            for class_name, averages in class_data.items():
                data.append({
                    'वर्ग': class_name,
                    'एकूण विद्यार्थी': len(averages),
                    'वर्गाची सरासरी': round(sum(averages) / len(averages), 2) if averages else 0
                })
            
            df = pd.DataFrame(data)
        
        else:
            flash('Invalid report type', 'error')
            return redirect(url_for('index'))
        
        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Report', index=False)
        
        output.seek(0)
        
        # Return file for download
        return send_file(
            output,
            as_attachment=True,
            download_name=f'school_report_{report_type}_{datetime.now().strftime("%Y%m%d")}.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        flash(f'Export error: {str(e)}', 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    school_app.run(host='0.0.0.0', port=5002, debug=True)