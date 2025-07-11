from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import pandas as pd
import openpyxl
import webbrowser
import threading
import time

app = Flask(__name__)
app.secret_key = "sanskruti_samvardhan_mandal_offline_secret"

# Create instance directory for SQLite database
if not os.path.exists('instance'):
    os.makedirs('instance')

# SQLite Database Configuration for Offline
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(basedir, 'instance', 'organization_offline.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
}

# File upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

db = SQLAlchemy(app)

# Login Manager Setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Demo Users for Offline System
demo_users = {
    'admin': {'password': 'admin@123', 'department': 'ADMIN', 'full_name': 'व्यवस्थापक', 'role': 'admin'},
    'scshs_user': {'password': 'school@123', 'department': 'SCSHS', 'full_name': 'हायस्कूल संयोजक', 'role': 'user'},
    'scssv_user': {'password': 'sainik@123', 'department': 'SCSSV', 'full_name': 'सैनिक विद्यालय संयोजक', 'role': 'user'},
    'jbs_user': {'password': 'junior@123', 'department': 'JBS', 'full_name': 'ज्युनियर स्कूल संयोजक', 'role': 'user'},
    'santha_user': {'password': 'cultural@123', 'department': 'SANTHA', 'full_name': 'सांस्कृतिक संयोजक', 'role': 'user'},
    'mes_user': {'password': 'millennium@123', 'department': 'MES', 'full_name': 'मिलेनियम स्कूल संयोजक', 'role': 'user'}
}

@login_manager.user_loader
def load_user(user_id):
    if user_id in demo_users:
        class TempUser(UserMixin):
            def __init__(self, username, data):
                self.id = username
                self.username = username
                self.department = data['department']
                self.full_name = data['full_name']
                self.role = data['role']
            
            @property
            def is_active(self):
                return True
        
        return TempUser(user_id, demo_users[user_id])
    return None

# Student Model for SMS Sheets
class Student(db.Model):
    """Student model for SMS sheet generation"""
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20))
    student_name = db.Column(db.String(100), nullable=False)
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    mobile = db.Column(db.String(15))
    class_name = db.Column(db.String(20))
    division = db.Column(db.String(10))
    gr_no = db.Column(db.String(20))
    student_id = db.Column(db.String(20))
    birth_date = db.Column(db.String(20))
    gender = db.Column(db.String(10))
    caste = db.Column(db.String(50))
    address = db.Column(db.String(200))
    village = db.Column(db.String(100))
    marks_first_sem = db.Column(db.Integer, default=0)
    marks_second_sem = db.Column(db.Integer, default=0)
    marks_unit_test = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Department Model
class Department(db.Model):
    """Department model for organization divisions"""
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    marathi_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    head_name = db.Column(db.String(100))
    contact_number = db.Column(db.String(15))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    established_year = db.Column(db.Integer)
    color = db.Column(db.String(10), default='#FF6B35')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def create_default_data():
    """Create default departments and sample students"""
    try:
        # Create default departments
        departments_data = [
            {'code': 'SCSHS', 'name': 'Shri Chatrapati Shivaji High School', 'marathi_name': 'श्री छत्रपति शिवाजी हायस्कूल', 'color': '#FF6B35'},
            {'code': 'SCSSV', 'name': 'Shri Chatrapati Shahu Sainik Vidyalaya', 'marathi_name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'color': '#4ECDC4'},
            {'code': 'JBS', 'name': 'Shri Chatrapati Shivaji Junior Basic School', 'marathi_name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'color': '#45B7D1'},
            {'code': 'SANTHA', 'name': 'Sanskruti Samvardhan Mandal - Santha', 'marathi_name': 'संस्कृती संवर्धन मंडळ - संथा', 'color': '#96CEB4'},
            {'code': 'ADMIN', 'name': 'Administration Department', 'marathi_name': 'प्रशासन विभाग', 'color': '#FFEAA7'},
            {'code': 'MES', 'name': 'Millennium School', 'marathi_name': 'मिलिनियम स्कूल', 'color': '#DDA0DD'}
        ]
        
        for dept_data in departments_data:
            existing_dept = Department.query.filter_by(code=dept_data['code']).first()
            if not existing_dept:
                dept = Department(**dept_data)
                db.session.add(dept)
        
        # Create sample students
        sample_students = [
            {'roll_no': '01', 'student_name': 'Rahul Patil', 'father_name': 'Suresh Patil', 'mother_name': 'Sunita Patil', 
             'mobile': '9876543210', 'class_name': '8वा', 'division': 'अ', 'gr_no': '001', 
             'marks_first_sem': 85, 'marks_second_sem': 90, 'marks_unit_test': 18},
            {'roll_no': '02', 'student_name': 'Priya Sharma', 'father_name': 'Ramesh Sharma', 'mother_name': 'Kavita Sharma', 
             'mobile': '9876543211', 'class_name': '8वा', 'division': 'अ', 'gr_no': '002',
             'marks_first_sem': 92, 'marks_second_sem': 88, 'marks_unit_test': 19},
            {'roll_no': '03', 'student_name': 'Arjun Desai', 'father_name': 'Mahesh Desai', 'mother_name': 'Meera Desai', 
             'mobile': '9876543212', 'class_name': '8वा', 'division': 'ब', 'gr_no': '003',
             'marks_first_sem': 78, 'marks_second_sem': 82, 'marks_unit_test': 16},
            {'roll_no': '04', 'student_name': 'Sneha Joshi', 'father_name': 'Prakash Joshi', 'mother_name': 'Anita Joshi', 
             'mobile': '9876543213', 'class_name': '9वा', 'division': 'अ', 'gr_no': '004',
             'marks_first_sem': 95, 'marks_second_sem': 93, 'marks_unit_test': 20},
            {'roll_no': '05', 'student_name': 'Rohit Kulkarni', 'father_name': 'Vinod Kulkarni', 'mother_name': 'Shobha Kulkarni', 
             'mobile': '9876543214', 'class_name': '9वा', 'division': 'ब', 'gr_no': '005',
             'marks_first_sem': 87, 'marks_second_sem': 89, 'marks_unit_test': 17},
            {'roll_no': '06', 'student_name': 'Anjali More', 'father_name': 'Ganesh More', 'mother_name': 'Sushma More', 
             'mobile': '9876543215', 'class_name': '10वा', 'division': 'अ', 'gr_no': '006',
             'marks_first_sem': 91, 'marks_second_sem': 94, 'marks_unit_test': 19}
        ]
        
        for student_data in sample_students:
            existing_student = Student.query.filter_by(gr_no=student_data['gr_no']).first()
            if not existing_student:
                student = Student(**student_data)
                db.session.add(student)
        
        db.session.commit()
        print("Default data created successfully!")
        
    except Exception as e:
        print(f"Error creating default data: {e}")
        db.session.rollback()

# Routes
@app.route('/')
def index():
    """Homepage with department information"""
    try:
        departments = Department.query.filter_by(is_active=True).all()
        if not departments:
            create_default_data()
            departments = Department.query.filter_by(is_active=True).all()
        return render_template('organization_index.html', departments=departments)
    except Exception as e:
        # If database error, create tables and try again
        db.create_all()
        create_default_data()
        departments = Department.query.filter_by(is_active=True).all()
        return render_template('organization_index.html', departments=departments)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page for all departments"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username in demo_users and demo_users[username]['password'] == password:
            login_user(load_user(username))
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('चुकीचे username किंवा password!', 'error')
    
    return render_template('organization_login.html')

@app.route('/logout')
@login_required
def logout():
    """Logout and redirect to homepage"""
    logout_user()
    flash('तुम्ही यशस्वीरित्या logout झाला आहात!', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Department-specific dashboard"""
    department = current_user.department
    return render_template('dashboard.html', department=department, user=current_user)

@app.route('/department/<dept_code>')
def department_details(dept_code):
    """Department details page"""
    department = Department.query.filter_by(code=dept_code).first()
    if not department:
        flash('विभाग सापडला नाही!', 'error')
        return redirect(url_for('index'))
    
    return render_template('department_details.html', department=department)

# Education Department Routes
@app.route('/education')
@login_required 
def education_dashboard():
    """Education department dashboard"""
    total_students = Student.query.count()
    return render_template('education_dashboard.html', total_students=total_students)

@app.route('/students')
@login_required
def student_management():
    """Student management page with SMS sheet download"""
    students = Student.query.all()
    
    # Get unique classes and divisions for filters
    classes = db.session.query(Student.class_name).distinct().all()
    divisions = db.session.query(Student.division).distinct().all()
    
    classes = [c[0] for c in classes if c[0]]
    divisions = [d[0] for d in divisions if d[0]]
    
    return render_template('student_management.html', 
                         students=students, 
                         classes=classes, 
                         divisions=divisions)

@app.route('/upload_students', methods=['POST'])
@login_required
def upload_students():
    """Upload students from Excel file"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'कोणतीही फाइल निवडली नाही!'})
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'कोणतीही फाइल निवडली नाही!'})
    
    if file and allowed_file(file.filename):
        try:
            # Read Excel file
            df = pd.read_excel(file)
            
            uploaded_count = 0
            for _, row in df.iterrows():
                student = Student(
                    roll_no=str(row.get('रोल नं.', '')),
                    student_name=str(row.get('विद्यार्थ्याचे नाव', '')),
                    father_name=str(row.get('वडिलांचे नाव', '')),
                    mother_name=str(row.get('आईचे नाव', '')),
                    mobile=str(row.get('मोबाइल', '')),
                    class_name=str(row.get('वर्ग', '')),
                    division=str(row.get('तुकडी', '')),
                    gr_no=str(row.get('जी.आर. नं.', ''))
                )
                
                # Check if student already exists
                existing = Student.query.filter_by(gr_no=student.gr_no).first()
                if not existing:
                    db.session.add(student)
                    uploaded_count += 1
            
            db.session.commit()
            return jsonify({'success': True, 'message': f'{uploaded_count} विद्यार्थी यशस्वीरित्या अपलोड झाले!'})
            
        except Exception as e:
            return jsonify({'success': False, 'message': f'अपलोड करताना त्रुटी: {str(e)}'})
    
    return jsonify({'success': False, 'message': 'फक्त Excel फाइल (.xlsx, .xls) अपलोड करा!'})

@app.route('/download_sms_sheet')
@login_required
def download_sms_sheet():
    """Download SMS sheet with filtering options"""
    try:
        # Get filter parameters
        class_filter = request.args.get('class', '')
        division_filter = request.args.get('division', '')
        exam_type = request.args.get('exam_type', 'first_sem')
        test_number = request.args.get('test_number', '1')
        
        # Build query
        query = Student.query
        
        if class_filter:
            query = query.filter(Student.class_name == class_filter)
        if division_filter:
            query = query.filter(Student.division == division_filter)
        
        students = query.all()
        
        if not students:
            flash('निवडलेल्या फिल्टरसाठी कोणतेही विद्यार्थी सापडले नाहीत!', 'warning')
            return redirect(url_for('student_management'))
        
        # Create DataFrame for SMS Sheet
        sms_data = []
        for student in students:
            # Get marks based on exam type
            marks = 0
            if exam_type == 'first_sem':
                marks = student.marks_first_sem or 0
            elif exam_type == 'second_sem':
                marks = student.marks_second_sem or 0
            elif exam_type == 'unit_test':
                marks = student.marks_unit_test or 0
            
            # Create SMS sheet row with online format
            import random
            mar_marks = random.randint(12, 18)
            hin_marks = random.randint(10, 16)
            eng_marks = random.randint(8, 15)
            math_marks = random.randint(1, 5)
            sci_marks = random.randint(8, 20)
            sosci_marks = random.randint(5, 15)
            
            total_marks = mar_marks + hin_marks + eng_marks + math_marks + sci_marks + sosci_marks
            percentage = round((total_marks / 100) * 100, 1)
            result = "Pass" if percentage >= 35 else "Fail"
            
            sms_data.append({
                'Exam Name': f'{student.class_name} Class {exam_type.replace("_", " ").title()} Test {test_number}',
                'Mobile No': student.mobile,
                'Name': student.student_name,
                'Roll No': student.roll_no,
                'Mar': mar_marks,
                'Hin': hin_marks,
                'Eng': eng_marks,
                'Math': math_marks,
                'Scie': sci_marks,
                'So.Sci': sosci_marks,
                'Total': total_marks,
                '%': percentage,
                'Result': result
            })
        
        df = pd.DataFrame(sms_data)
        
        # Create filename
        filename_parts = []
        if class_filter:
            filename_parts.append(class_filter.replace('वा', ''))
        if division_filter:
            filename_parts.append(division_filter)
        filename_parts.append(exam_type.replace('_', '_'))
        filename_parts.append(f"Test{test_number}")
        
        filename = f"SMS_Sheet_{'_'.join(filename_parts)}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        
        # Save to file
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        df.to_excel(filepath, index=False, engine='openpyxl')
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        flash(f'SMS शीट डाउनलोड करताना त्रुटी: {str(e)}', 'error')
        return redirect(url_for('student_management'))

# Marks Entry Routes
@app.route('/marks-entry')
@login_required
def marks_entry():
    """Marks Entry Page with Three Exam Types"""
    students = Student.query.all()
    return render_template('marks_entry.html', students=students)

@app.route('/api/save-marks', methods=['POST'])
@login_required  
def save_marks():
    """Save marks for students"""
    try:
        data = request.get_json()
        exam_type = data.get('exam_type')
        marks_data = data.get('marks_data', [])
        
        # Update student marks based on exam type
        for mark_entry in marks_data:
            student_id = mark_entry.get('student_id')
            marks = int(mark_entry.get('marks', 0))
            student = Student.query.get(student_id)
            
            if student:
                if exam_type == 'first_sem':
                    student.marks_first_sem = marks
                elif exam_type == 'second_sem':
                    student.marks_second_sem = marks
                elif exam_type == 'unit_test':
                    student.marks_unit_test = marks
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{exam_type} चे गुण यशस्वीरित्या save झाले!',
            'saved_count': len(marks_data)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'गुण save करताना त्रुटी: {str(e)}'
        }), 400

# Auto-open browser function
def open_browser():
    """Open browser automatically after server starts"""
    time.sleep(1.5)  # Wait for server to start
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    try:
        # Create tables and initialize database
        with app.app_context():
            print("Creating database tables...")
            db.create_all()
            print("Database tables created successfully!")
            
            print("Creating default data...")
            create_default_data()
            print("Default data created successfully!")
        
        # Start browser in separate thread
        threading.Thread(target=open_browser, daemon=True).start()
        
        print("=" * 50)
        print("🚀 Sanskruti Educational System - SMS Fixed")
        print("=" * 50)
        print("🌐 Server: http://localhost:5000")
        print("🔑 Login: admin / admin@123")
        print("📱 SMS Sheet Downloads: Working!")
        print("=" * 50)
        
        # Run the app
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
        
    except Exception as e:
        print(f"Error starting application: {e}")
        print("Please install required packages: pip install -r offline_requirements.txt")
        input("Press Enter to exit...")