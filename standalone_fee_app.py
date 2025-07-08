#!/usr/bin/env python3
"""
Standalone Fee Management System
Independent Flask application that can be deployed separately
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
app.secret_key = os.environ.get("SESSION_SECRET", "fee_app_secret_key")

# Database configuration - can work with PostgreSQL or SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///fee_management.db')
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
    """User authentication model for fee collection tables."""
    __tablename__ = 'fee_users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    table_name = db.Column(db.String(50), nullable=False)  # Table1, Table2, Table3, Admin
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    """Student model."""
    __tablename__ = 'fee_students'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    standard = db.Column(db.String(10), nullable=False)
    division = db.Column(db.String(10), nullable=False)
    admission_number = db.Column(db.String(20), unique=True, nullable=False)
    mobile_number = db.Column(db.String(15), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

class FeeType(db.Model):
    """Fee type model."""
    __tablename__ = 'fee_types'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False, default=0.0)
    category = db.Column(db.String(50), default="नियमित फी")
    created_at = db.Column(db.DateTime, default=datetime.now)

class Receipt(db.Model):
    """Receipt model."""
    __tablename__ = 'fee_receipts'
    
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(20), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('fee_students.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(50), nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('fee_users.id'), nullable=True)
    
    # Relationships
    student = db.relationship('Student', backref='receipts')
    created_by = db.relationship('User', backref='receipts')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    """Home page - redirect to login if not authenticated, else dashboard"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('fee_login.html')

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
    
    return render_template('fee_login.html')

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
    total_receipts = Receipt.query.count()
    recent_receipts = Receipt.query.order_by(Receipt.payment_date.desc()).limit(5).all()
    
    stats = {
        'total_students': total_students,
        'total_receipts': total_receipts,
        'total_amount': db.session.query(db.func.sum(Receipt.total_amount)).scalar() or 0
    }
    
    return render_template('fee_dashboard.html', stats=stats, recent_receipts=recent_receipts)

@app.route('/students')
@login_required
def students():
    """Student management page"""
    students = Student.query.all()
    return render_template('fee_students.html', students=students)

@app.route('/fee-collection')
@login_required
def fee_collection():
    """Fee collection page"""
    students = Student.query.all()
    fee_types = FeeType.query.all()
    return render_template('fee_collection.html', students=students, fee_types=fee_types)

@app.route('/reports')
@login_required
def reports():
    """Reports page"""
    receipts = Receipt.query.order_by(Receipt.payment_date.desc()).all()
    return render_template('fee_reports.html', receipts=receipts)

@app.route('/api/collect-fee', methods=['POST'])
@login_required
def collect_fee():
    """API endpoint to collect fee"""
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        amount = float(data.get('amount', 0))
        payment_mode = data.get('payment_mode', 'Cash')
        
        # Create receipt
        receipt = Receipt(
            receipt_number=f"REC{datetime.now().strftime('%Y%m%d%H%M%S')}",
            student_id=student_id,
            total_amount=amount,
            payment_mode=payment_mode,
            created_by_user_id=current_user.id
        )
        
        db.session.add(receipt)
        db.session.commit()
        
        return jsonify({'status': 'success', 'receipt_id': receipt.id})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

def create_default_data():
    """Create default users and sample data"""
    # Create default users
    users_data = [
        {'username': 'admin', 'password': 'admin123', 'table_name': 'Admin', 'is_admin': True},
        {'username': 'table1', 'password': 'table123', 'table_name': 'Table1', 'is_admin': False},
        {'username': 'table2', 'password': 'table123', 'table_name': 'Table2', 'is_admin': False},
        {'username': 'table3', 'password': 'table123', 'table_name': 'Table3', 'is_admin': False},
    ]
    
    for user_data in users_data:
        if not User.query.filter_by(username=user_data['username']).first():
            user = User(
                username=user_data['username'],
                table_name=user_data['table_name'],
                is_admin=user_data['is_admin']
            )
            user.set_password(user_data['password'])
            db.session.add(user)
    
    # Create sample fee types
    fee_types_data = [
        {'name': 'शाळा फी', 'amount': 1000.0, 'category': 'नियमित फी'},
        {'name': 'परीक्षा फी', 'amount': 200.0, 'category': 'नियमित फी'},
        {'name': 'खेळ फी', 'amount': 150.0, 'category': 'नियमित फी'},
        {'name': 'वाहतूक फी', 'amount': 500.0, 'category': 'नियमित फी'},
    ]
    
    for fee_data in fee_types_data:
        if not FeeType.query.filter_by(name=fee_data['name']).first():
            fee_type = FeeType(**fee_data)
            db.session.add(fee_type)
    
    # Create sample students
    students_data = [
        {'name': 'राहुल शर्मा', 'roll_number': '001', 'standard': '10', 'division': 'अ', 'admission_number': 'ADM001'},
        {'name': 'प्रिया पाटील', 'roll_number': '002', 'standard': '10', 'division': 'अ', 'admission_number': 'ADM002'},
        {'name': 'अमित देसाई', 'roll_number': '003', 'standard': '9', 'division': 'ब', 'admission_number': 'ADM003'},
    ]
    
    for student_data in students_data:
        if not Student.query.filter_by(admission_number=student_data['admission_number']).first():
            student = Student(**student_data)
            db.session.add(student)
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_data()
    
    app.run(host='0.0.0.0', port=5001, debug=True)