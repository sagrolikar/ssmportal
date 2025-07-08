#!/usr/bin/env python3
"""
Standalone School Report Management System
Independent Flask application for student analytics and academic management
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
import logging

# Create Flask application
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "school_report_secret_key")

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///school_reports.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    "pool_recycle": 300,
}

db = SQLAlchemy(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Set up logging
logging.basicConfig(level=logging.DEBUG)

# Models
class User(UserMixin, db.Model):
    """User authentication model for report system."""
    __tablename__ = 'report_users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # Teacher, Admin, Principal
    full_name = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(100), nullable=True)  # For teachers
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    """Student model for report system."""
    __tablename__ = 'report_students'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    standard = db.Column(db.String(10), nullable=False)
    division = db.Column(db.String(10), nullable=False)
    admission_number = db.Column(db.String(20), unique=True, nullable=False)
    father_name = db.Column(db.String(100), nullable=True)
    mother_name = db.Column(db.String(100), nullable=True)
    mobile_number = db.Column(db.String(15), nullable=True)
    address = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Subject(db.Model):
    """Subject model."""
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), nullable=False)
    standard = db.Column(db.String(10), nullable=False)
    max_marks = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Exam(db.Model):
    """Exam model."""
    __tablename__ = 'exams'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)  # Unit Test, Half Yearly, Annual
    standard = db.Column(db.String(10), nullable=False)
    exam_date = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Result(db.Model):
    """Result model for storing marks."""
    __tablename__ = 'results'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('report_students.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    marks_obtained = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    grade = db.Column(db.String(5), nullable=True)
    remarks = db.Column(db.Text, nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('report_users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    student = db.relationship('Student', backref='results')
    subject = db.relationship('Subject', backref='results')
    exam = db.relationship('Exam', backref='results')
    created_by = db.relationship('User', backref='results')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    """Home page - redirect to login if not authenticated, else dashboard"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('report_login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('report_login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    # Get basic statistics
    total_students = Student.query.count()
    total_subjects = Subject.query.count()
    total_exams = Exam.query.count()
    recent_results = Result.query.order_by(Result.created_at.desc()).limit(10).all()
    
    stats = {
        'total_students': total_students,
        'total_subjects': total_subjects,
        'total_exams': total_exams,
        'total_results': Result.query.count()
    }
    
    return render_template('report_dashboard.html', stats=stats, recent_results=recent_results)

@app.route('/students')
@login_required
def students():
    """Student management page"""
    students = Student.query.all()
    return render_template('report_students.html', students=students)

@app.route('/subjects')
@login_required
def subjects():
    """Subject management page"""
    subjects = Subject.query.all()
    return render_template('report_subjects.html', subjects=subjects)

@app.route('/exams')
@login_required
def exams():
    """Exam management page"""
    exams = Exam.query.order_by(Exam.exam_date.desc()).all()
    return render_template('report_exams.html', exams=exams)

@app.route('/results')
@login_required
def results():
    """Results management page"""
    results = Result.query.order_by(Result.created_at.desc()).all()
    students = Student.query.all()
    subjects = Subject.query.all()
    exams = Exam.query.all()
    return render_template('report_results.html', 
                         results=results, students=students, 
                         subjects=subjects, exams=exams)

@app.route('/analytics')
@login_required
def analytics():
    """Analytics and performance reports"""
    # Get class-wise performance
    class_performance = db.session.query(
        Student.standard,
        db.func.avg(Result.marks_obtained).label('avg_marks'),
        db.func.count(Result.id).label('total_results')
    ).join(Result).group_by(Student.standard).all()
    
    # Get subject-wise performance
    subject_performance = db.session.query(
        Subject.name,
        db.func.avg(Result.marks_obtained).label('avg_marks'),
        db.func.count(Result.id).label('total_results')
    ).join(Result).group_by(Subject.name).all()
    
    return render_template('report_analytics.html', 
                         class_performance=class_performance,
                         subject_performance=subject_performance)

@app.route('/api/add-result', methods=['POST'])
@login_required
def add_result():
    """API endpoint to add result"""
    try:
        data = request.get_json()
        
        result = Result(
            student_id=data.get('student_id'),
            subject_id=data.get('subject_id'),
            exam_id=data.get('exam_id'),
            marks_obtained=int(data.get('marks_obtained', 0)),
            max_marks=int(data.get('max_marks', 100)),
            grade=data.get('grade'),
            remarks=data.get('remarks'),
            created_by_user_id=current_user.id
        )
        
        db.session.add(result)
        db.session.commit()
        
        return jsonify({'status': 'success', 'result_id': result.id})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/student-report/<int:student_id>')
@login_required
def student_report(student_id):
    """Individual student performance report"""
    student = Student.query.get_or_404(student_id)
    results = Result.query.filter_by(student_id=student_id).order_by(Result.created_at.desc()).all()
    
    return render_template('individual_student_report.html', 
                         student=student, results=results)

def create_default_data():
    """Create default users and sample data"""
    # Create default users
    users_data = [
        {'username': 'admin', 'password': 'admin123', 'role': 'Admin', 'full_name': 'System Administrator'},
        {'username': 'principal', 'password': 'principal123', 'role': 'Principal', 'full_name': 'School Principal'},
        {'username': 'teacher1', 'password': 'teacher123', 'role': 'Teacher', 'full_name': 'मराठी शिक्षक', 'subject': 'मराठी'},
        {'username': 'teacher2', 'password': 'teacher123', 'role': 'Teacher', 'full_name': 'गणित शिक्षक', 'subject': 'गणित'},
    ]
    
    for user_data in users_data:
        if not User.query.filter_by(username=user_data['username']).first():
            user = User(
                username=user_data['username'],
                role=user_data['role'],
                full_name=user_data['full_name'],
                subject=user_data.get('subject')
            )
            user.set_password(user_data['password'])
            db.session.add(user)
    
    # Create sample subjects
    subjects_data = [
        {'name': 'मराठी', 'code': 'MAR', 'standard': '10', 'max_marks': 100},
        {'name': 'हिंदी', 'code': 'HIN', 'standard': '10', 'max_marks': 100},
        {'name': 'English', 'code': 'ENG', 'standard': '10', 'max_marks': 100},
        {'name': 'गणित', 'code': 'MATH', 'standard': '10', 'max_marks': 100},
        {'name': 'विज्ञान', 'code': 'SCI', 'standard': '10', 'max_marks': 100},
        {'name': 'सामाजिक शास्त्र', 'code': 'SST', 'standard': '10', 'max_marks': 100},
    ]
    
    for subject_data in subjects_data:
        if not Subject.query.filter_by(name=subject_data['name'], standard=subject_data['standard']).first():
            subject = Subject(**subject_data)
            db.session.add(subject)
    
    # Create sample students
    students_data = [
        {'name': 'राहुल शर्मा', 'roll_number': '001', 'standard': '10', 'division': 'अ', 'admission_number': 'ADM001', 'father_name': 'विकास शर्मा'},
        {'name': 'प्रिया पाटील', 'roll_number': '002', 'standard': '10', 'division': 'अ', 'admission_number': 'ADM002', 'father_name': 'सुनील पाटील'},
        {'name': 'अमित देसाई', 'roll_number': '003', 'standard': '9', 'division': 'ब', 'admission_number': 'ADM003', 'father_name': 'रमेश देसाई'},
    ]
    
    for student_data in students_data:
        if not Student.query.filter_by(admission_number=student_data['admission_number']).first():
            student = Student(**student_data)
            db.session.add(student)
    
    # Create sample exams
    exams_data = [
        {'name': 'प्रथम युनिट चाचणी', 'exam_type': 'Unit Test', 'standard': '10', 'exam_date': datetime(2025, 6, 15)},
        {'name': 'अर्धवार्षिक परीक्षा', 'exam_type': 'Half Yearly', 'standard': '10', 'exam_date': datetime(2025, 9, 15)},
        {'name': 'वार्षिक परीक्षा', 'exam_type': 'Annual', 'standard': '10', 'exam_date': datetime(2025, 3, 15)},
    ]
    
    for exam_data in exams_data:
        if not Exam.query.filter_by(name=exam_data['name']).first():
            exam = Exam(**exam_data)
            db.session.add(exam)
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            create_default_data()
            print("✅ Database और default data successfully created!")
        except Exception as e:
            print(f"Database setup error: {e}")
    
    print("🚀 Starting School Report System on port 5003...")
    app.run(host='0.0.0.0', port=5003, debug=True)