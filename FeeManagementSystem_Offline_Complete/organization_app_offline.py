#!/usr/bin/env python3
"""
संस्कृती संवर्धन मंडळ - Complete Offline Educational Management System
Runs completely offline with SQLite database
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import pandas as pd
import json
import os
import tempfile
from datetime import datetime
import webbrowser
import threading
import time

app = Flask(__name__)
app.secret_key = 'sanskruti_samvardhan_mandal_offline_key_2025'

# Configure login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Database configuration
DATABASE = 'sanskruti_education.db'
UPLOAD_FOLDER = 'temp_uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class User(UserMixin):
    def __init__(self, id, username, department):
        self.id = id
        self.username = username
        self.department = department

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if user:
        return User(user['id'], user['username'], user['department'])
    return None

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize database with tables and demo data"""
    conn = get_db_connection()
    
    # Create users table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            department TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create students table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            marathi_name TEXT NOT NULL,
            english_name TEXT,
            standard TEXT NOT NULL,
            father_name_marathi TEXT,
            mother_name_marathi TEXT,
            mobile TEXT,
            address TEXT,
            village TEXT,
            caste TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert demo users if not exists
    demo_users = [
        ('admin', generate_password_hash('admin123'), 'ADMIN'),
        ('scshs', generate_password_hash('scshs123'), 'SCSHS'),
        ('scssv', generate_password_hash('scssv123'), 'SCSSV'),
        ('jbs', generate_password_hash('jbs123'), 'JBS'),
        ('santha', generate_password_hash('santha123'), 'SANTHA')
    ]
    
    for username, password_hash, department in demo_users:
        existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        if not existing:
            conn.execute('INSERT INTO users (username, password_hash, department) VALUES (?, ?, ?)',
                        (username, password_hash, department))
    
    conn.commit()
    conn.close()
    print("✓ Database initialized successfully")

@app.route('/')
def dashboard():
    """Main organizational dashboard"""
    departments = [
        {'id': 'scshs', 'name': 'SCSHS', 'full_name': 'संस्कृती चंद्रशेखर सामाजिक हायस्कूल', 'color': '#FF6B35'},
        {'id': 'scssv', 'name': 'SCSSV', 'full_name': 'संस्कृती चंद्रशेखर सैनिक विद्यालय', 'color': '#004E89'},
        {'id': 'jbs', 'name': 'JBS', 'full_name': 'जूनियर बेसिक स्कूल', 'color': '#009639'},
        {'id': 'santha', 'name': 'SANTHA', 'full_name': 'सांस्कृतिक विभाग', 'color': '#7209B7'},
        {'id': 'admin', 'name': 'ADMIN', 'full_name': 'प्रशासकीय विभाग', 'color': '#A0153E'}
    ]
    
    # Add statistics for dashboard
    conn = get_db_connection()
    total_students = conn.execute('SELECT COUNT(*) as count FROM students').fetchone()['count']
    total_users = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    conn.close()
    
    # Check if temp uploads exist
    temp_file = os.path.join(UPLOAD_FOLDER, 'latest_upload.json')
    uploaded_students = 0
    if os.path.exists(temp_file):
        try:
            with open(temp_file, 'r', encoding='utf-8') as f:
                uploaded_data = json.load(f)
                uploaded_students = len(uploaded_data)
        except:
            pass
    
    stats = {
        'total_students': total_students,
        'uploaded_students': uploaded_students,
        'total_users': total_users,
        'system_status': 'Active'
    }
    
    return render_template('main_dashboard.html', departments=departments, stats=stats)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            login_user(User(user['id'], user['username'], user['department']))
            session['department'] = user['department']
            flash(f'Welcome {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('login'))

@app.route('/school-reports/students')
@login_required
def school_report_students():
    """Student management page with uploaded data"""
    students = []
    
    # Load from temp file if available
    temp_file = os.path.join(UPLOAD_FOLDER, 'latest_upload.json')
    if os.path.exists(temp_file):
        try:
            with open(temp_file, 'r', encoding='utf-8') as f:
                uploaded_students = json.load(f)
            
            # Convert to format expected by template
            for student in uploaded_students:
                students.append({
                    'id': student.get('roll_no', ''),
                    'name': student.get('marathi_name', student.get('english_name', '')),
                    'roll_number': student.get('roll_no', ''),
                    'standard': student.get('standard', ''),
                    'division': 'अ',  # Default division
                    'admission_number': f"ADM{student.get('roll_no', '')}",
                    'father_name': student.get('father_name_marathi', 'N/A'),
                    'mobile_number': student.get('mobile', 'N/A')
                })
        except Exception as e:
            print(f"Error loading students: {e}")
    
    # Load from database if no temp file
    if not students:
        conn = get_db_connection()
        db_students = conn.execute('SELECT * FROM students ORDER BY roll_no').fetchall()
        conn.close()
        
        for student in db_students:
            students.append({
                'id': student['id'],
                'name': student['marathi_name'],
                'roll_number': student['roll_no'],
                'standard': student['standard'],
                'division': 'अ',
                'admission_number': f"ADM{student['roll_no']}",
                'father_name': student['father_name_marathi'] or 'N/A',
                'mobile_number': student['mobile'] or 'N/A'
            })
    
    return render_template('student_management.html', students=students)

@app.route('/upload-students', methods=['GET', 'POST'])
@login_required
def upload_students():
    """Excel upload page"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected!', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected!', 'danger')
            return redirect(request.url)
        
        if file and file.filename.lower().endswith(('.xlsx', '.xls')):
            try:
                # Read Excel file
                df = pd.read_excel(file)
                
                # Convert to JSON and save
                students_data = []
                for _, row in df.iterrows():
                    student = {}
                    for col in df.columns:
                        student[col.lower().replace(' ', '_')] = str(row[col]) if pd.notna(row[col]) else ''
                    students_data.append(student)
                
                # Save to temp file
                temp_file = os.path.join(UPLOAD_FOLDER, 'latest_upload.json')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(students_data, f, ensure_ascii=False, indent=2)
                
                session['has_uploaded_data'] = True
                flash(f'✓ Successfully uploaded {len(students_data)} students!', 'success')
                return redirect(url_for('school_report_students'))
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'danger')
    
    return render_template('upload_students.html')

@app.route('/school-reports/download-excel')
def download_students_excel():
    """Download students data as Excel"""
    try:
        # Load students data
        students_data = []
        temp_file = os.path.join(UPLOAD_FOLDER, 'latest_upload.json')
        
        if os.path.exists(temp_file):
            with open(temp_file, 'r', encoding='utf-8') as f:
                uploaded_students = json.load(f)
            
            for student in uploaded_students:
                student_row = {
                    'Roll No / रोल नंबर': str(student.get('roll_no', '')),
                    'Class / वर्ग': str(student.get('standard', '')),
                    'Marathi Name / मराठी नाव': str(student.get('marathi_name', '')),
                    'Father Name / वडील नाव': str(student.get('father_name_marathi', '')),
                    'Caste / जात': str(student.get('caste', '')),
                    'Mobile No / मोबाइल नंबर': str(student.get('mobile', ''))
                }
                students_data.append(student_row)
        
        if not students_data:
            return "No student data found", 404
        
        # Create Excel file
        df = pd.DataFrame(students_data)
        temp_fd, temp_path = tempfile.mkstemp(suffix='.xlsx')
        
        try:
            with pd.ExcelWriter(temp_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Students_Data', index=False, startrow=3)
                
                workbook = writer.book
                worksheet = writer.sheets['Students_Data']
                
                # Add headers
                worksheet['A1'] = 'संस्कृती संवर्धन मंडळ - Student Database'
                worksheet['A2'] = f'Total Students: {len(students_data)} | Date: {datetime.now().strftime("%d/%m/%Y")}'
                
                from openpyxl.styles import Font
                worksheet['A1'].font = Font(size=14, bold=True)
                worksheet['A2'].font = Font(size=12, bold=True)
            
            # Generate filename
            current_date = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'Students_Data_{current_date}.xlsx'
            
            return send_file(
                temp_path,
                as_attachment=True,
                download_name=filename,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            
        finally:
            try:
                os.close(temp_fd)
                os.unlink(temp_path)
            except:
                pass
        
    except Exception as e:
        return f"Error: {str(e)}", 500

def open_browser():
    """Open browser after server starts"""
    time.sleep(3)
    try:
        webbrowser.open('http://localhost:5000')
        print("✅ Browser opened successfully!")
    except Exception as e:
        print(f"❌ Could not open browser: {e}")
        print("🔗 Please manually open: http://localhost:5000")

if __name__ == '__main__':
    print("="*60)
    print("🚀 Starting संस्कृती संवर्धन मंडळ Educational Management System")
    print("="*60)
    print("📊 Initializing database...")
    
    # Initialize database
    init_database()
    
    print("🌐 Starting web server on port 5000...")
    print("📱 Browser will open automatically...")
    print("🔗 Manual URL: http://localhost:5000")
    print("="*60)
    
    # Start browser in background
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start Flask app
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except Exception as e:
        print(f"❌ Server error: {e}")
        print("🔄 Please try running again or check if port 5000 is available.")
        input("Press Enter to exit...")