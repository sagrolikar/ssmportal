#!/usr/bin/env python3
"""
Simple Organizational Website - Clean and Independent
No integration with fee management or school report systems
Only external links to separate applications
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

# Create Flask application
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "org_secret_key")

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///organizational.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Models
class OrganizationUser(db.Model):
    """Simple user model for organizational website only"""
    __tablename__ = 'org_users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    department = db.Column(db.String(50), nullable=False)  # SCSHS, SCSSV, JBS, SANTHA, ADMIN
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), default='user')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_id(self):
        """Required by Flask-Login"""
        return str(self.id)
    
    def is_authenticated(self):
        """Required by Flask-Login"""
        return True
    
    def is_anonymous(self):
        """Required by Flask-Login"""
        return False

class Department(db.Model):
    """Department information"""
    __tablename__ = 'org_departments'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    marathi_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    head_name = db.Column(db.String(100))
    contact_number = db.Column(db.String(15))
    email = db.Column(db.String(120))
    established_year = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, default=True)

@login_manager.user_loader
def load_user(user_id):
    return OrganizationUser.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    """Main organizational homepage"""
    departments = Department.query.filter_by(is_active=True).all()
    return render_template('simple_org_index.html', departments=departments)

@app.route('/department/<department_code>')
def department_detail(department_code):
    """Department specific page"""
    department = Department.query.filter_by(code=department_code).first_or_404()
    return render_template('simple_org_department.html', department=department)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Simple login for organizational website"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = OrganizationUser.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('simple_org_login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard based on department"""
    department = Department.query.filter_by(code=current_user.department).first()
    
    # External system URLs - separate applications
    external_systems = {
        'fee_system_url': 'https://your-fee-system.replit.dev',  # Your separate fee management app
        'school_report_url': 'https://24373a95-35a7-4535-a203-88f9d2edbfee-00-39u168otf44yc.pike.replit.dev/'
    }
    
    return render_template('simple_org_dashboard.html', 
                         department=department, 
                         user=current_user,
                         external_systems=external_systems)

def create_default_data():
    """Create default departments and users"""
    # Create departments
    departments_data = [
        {'code': 'SCSHS', 'name': 'Sanskruti Comprehensive School and Higher Secondary', 'marathi_name': 'संस्कृती व्यापक शाळा आणि उच्च माध्यमिक', 'description': 'Complete secondary education', 'established_year': 2010},
        {'code': 'SCSSV', 'name': 'Sanskruti Comprehensive Sainik School Vidyalaya', 'marathi_name': 'संस्कृती व्यापक सैनिक शाळा विद्यालय', 'description': 'Military-style education', 'established_year': 2015},
        {'code': 'JBS', 'name': 'Junior Basic School', 'marathi_name': 'कनिष्ठ मूलभूत शाळा', 'description': 'Primary education foundation', 'established_year': 2008},
        {'code': 'SANTHA', 'name': 'Cultural Department', 'marathi_name': 'सांस्कृतिक विभाग', 'description': 'Cultural activities and events', 'established_year': 2005},
        {'code': 'ADMIN', 'name': 'Administration', 'marathi_name': 'प्रशासन विभाग', 'description': 'Administrative management', 'established_year': 2005}
    ]
    
    for dept_data in departments_data:
        if not Department.query.filter_by(code=dept_data['code']).first():
            dept = Department(**dept_data)
            db.session.add(dept)
    
    # Create default users
    users_data = [
        {'username': 'admin', 'password': 'admin123', 'department': 'ADMIN', 'full_name': 'System Administrator', 'role': 'admin'},
        {'username': 'scshs_user', 'password': 'scshs123', 'department': 'SCSHS', 'full_name': 'SCSHS User', 'role': 'user'},
        {'username': 'scssv_user', 'password': 'scssv123', 'department': 'SCSSV', 'full_name': 'SCSSV User', 'role': 'user'},
        {'username': 'jbs_user', 'password': 'jbs123', 'department': 'JBS', 'full_name': 'JBS User', 'role': 'user'},
        {'username': 'santha_user', 'password': 'santha123', 'department': 'SANTHA', 'full_name': 'Cultural User', 'role': 'user'},
    ]
    
    for user_data in users_data:
        if not OrganizationUser.query.filter_by(username=user_data['username']).first():
            user = OrganizationUser(
                username=user_data['username'],
                department=user_data['department'],
                full_name=user_data['full_name'],
                role=user_data['role']
            )
            user.set_password(user_data['password'])
            db.session.add(user)
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_data()
    
    app.run(host='0.0.0.0', port=5000, debug=True)