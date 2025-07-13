#!/usr/bin/env python3
"""
Complete Fee Management System - Offline Version
संस्कृती संवर्धन मंडळ Fee Collection System
Based on the original fee management model
"""

import os
import sys
import sqlite3
import json
import pandas as pd
import openpyxl
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy.orm import DeclarativeBase
import webbrowser
import threading
import time

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize Flask and SQLAlchemy
app = Flask(__name__)
app.secret_key = 'fee_management_offline_system_2025'

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fee_management_offline.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Initialize extensions
db = SQLAlchemy(model_class=Base)
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), default='counter')

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    father_name = db.Column(db.String(120))
    class_name = db.Column(db.String(20))
    division = db.Column(db.String(10))
    roll_number = db.Column(db.String(10))
    mobile = db.Column(db.String(15))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class FeeType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), default='Regular')
    is_active = db.Column(db.Boolean, default=True)

class Receipt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(20), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(20), default='Cash')
    utr_number = db.Column(db.String(50))
    collected_by = db.Column(db.String(80))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('Student', backref=db.backref('receipts', lazy=True))

class FeePayment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    receipt_id = db.Column(db.Integer, db.ForeignKey('receipt.id'), nullable=False)
    fee_type_id = db.Column(db.Integer, db.ForeignKey('fee_type.id'), nullable=False)
    amount_paid = db.Column(db.Float, nullable=False)
    
    receipt = db.relationship('Receipt', backref=db.backref('payments', lazy=True))
    fee_type = db.relationship('FeeType', backref=db.backref('payments', lazy=True))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_database():
    """Initialize database with default data"""
    with app.app_context():
        db.create_all()
        
        # Create default users if not exist
        if not User.query.first():
            users = [
                {'username': 'admin', 'password': 'admin123', 'full_name': 'Administrator', 'role': 'admin'},
                {'username': 'table1', 'password': 'table123', 'full_name': 'Table 1 Counter', 'role': 'counter'},
                {'username': 'table2', 'password': 'table123', 'full_name': 'Table 2 Counter', 'role': 'counter'},
                {'username': 'table3', 'password': 'table123', 'full_name': 'Table 3 Counter', 'role': 'counter'},
            ]
            
            for user_data in users:
                user = User(
                    username=user_data['username'],
                    password_hash=generate_password_hash(user_data['password']),
                    full_name=user_data['full_name'],
                    role=user_data['role']
                )
                db.session.add(user)
        
        # Create default fee types if not exist
        if not FeeType.query.first():
            fee_types = [
                {'name': 'शैक्षणिक शुल्क', 'amount': 2500.0, 'category': 'Regular'},
                {'name': 'प्रवेश शुल्क', 'amount': 500.0, 'category': 'Regular'},
                {'name': 'वार्षिक शुल्क', 'amount': 1000.0, 'category': 'Regular'},
                {'name': 'खेळ शुल्क', 'amount': 300.0, 'category': 'Regular'},
                {'name': 'ग्रंथालय शुल्क', 'amount': 200.0, 'category': 'Regular'},
            ]
            
            for fee_data in fee_types:
                fee_type = FeeType(
                    name=fee_data['name'],
                    amount=fee_data['amount'],
                    category=fee_data['category']
                )
                db.session.add(fee_type)
        
        db.session.commit()
        print("✅ Database initialized with default data")

# Routes
@app.route('/')
def index():
    return render_template('fee_index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash(f'स्वागत {user.full_name}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('चुकीचे username किंवा password', 'error')
    
    return render_template('fee_login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('यशस्वीरित्या logout झाले', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get dashboard statistics
    total_students = Student.query.count()
    total_receipts = Receipt.query.count()
    total_collected = db.session.query(db.func.sum(Receipt.total_amount)).scalar() or 0
    
    # Recent receipts
    recent_receipts = Receipt.query.order_by(Receipt.created_at.desc()).limit(5).all()
    
    return render_template('fee_dashboard.html', 
                         total_students=total_students,
                         total_receipts=total_receipts,
                         total_collected=total_collected,
                         recent_receipts=recent_receipts)

@app.route('/students')
@login_required
def students():
    page = request.args.get('page', 1, type=int)
    students = Student.query.paginate(
        page=page, per_page=20, error_out=False)
    return render_template('fee_students.html', students=students)

@app.route('/add_student', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        try:
            student = Student(
                student_id=request.form['student_id'],
                name=request.form['name'],
                father_name=request.form['father_name'],
                class_name=request.form['class_name'],
                division=request.form['division'],
                roll_number=request.form['roll_number'],
                mobile=request.form['mobile'],
                address=request.form['address']
            )
            db.session.add(student)
            db.session.commit()
            flash('विद्यार्थी यशस्वीरित्या जोडला गेला', 'success')
            return redirect(url_for('students'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'error')
    
    return render_template('fee_add_student.html')

@app.route('/fee_collection')
@login_required
def fee_collection():
    students = Student.query.all()
    fee_types = FeeType.query.filter_by(is_active=True).all()
    return render_template('fee_collection.html', students=students, fee_types=fee_types)

@app.route('/collect_fee', methods=['POST'])
@login_required
def collect_fee():
    try:
        student_id = request.form['student_id']
        payment_mode = request.form['payment_mode']
        utr_number = request.form.get('utr_number', '')
        
        # Generate receipt number
        receipt_count = Receipt.query.count() + 1
        receipt_number = f"RC{receipt_count:06d}"
        
        # Calculate total amount
        total_amount = 0
        selected_fees = []
        
        for fee_type_id, amount in request.form.items():
            if fee_type_id.startswith('fee_') and amount:
                fee_id = int(fee_type_id.replace('fee_', ''))
                amount = float(amount)
                total_amount += amount
                selected_fees.append({'fee_type_id': fee_id, 'amount': amount})
        
        if total_amount == 0:
            flash('कृपया किमान एक फी निवडा', 'error')
            return redirect(url_for('fee_collection'))
        
        # Create receipt
        receipt = Receipt(
            receipt_number=receipt_number,
            student_id=student_id,
            total_amount=total_amount,
            payment_mode=payment_mode,
            utr_number=utr_number,
            collected_by=current_user.username
        )
        db.session.add(receipt)
        db.session.flush()
        
        # Create fee payments
        for fee_data in selected_fees:
            payment = FeePayment(
                receipt_id=receipt.id,
                fee_type_id=fee_data['fee_type_id'],
                amount_paid=fee_data['amount']
            )
            db.session.add(payment)
        
        db.session.commit()
        flash(f'फी यशस्वीरित्या जमा झाली. Receipt No: {receipt_number}', 'success')
        return redirect(url_for('view_receipt', receipt_id=receipt.id))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('fee_collection'))

@app.route('/receipt/<int:receipt_id>')
@login_required
def view_receipt(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    return render_template('fee_receipt.html', receipt=receipt)

@app.route('/reports')
@login_required
def reports():
    # Monthly collection report
    monthly_data = db.session.query(
        db.func.strftime('%Y-%m', Receipt.created_at).label('month'),
        db.func.sum(Receipt.total_amount).label('total')
    ).group_by('month').order_by('month').all()
    
    # Fee type wise collection
    fee_wise_data = db.session.query(
        FeeType.name,
        db.func.sum(FeePayment.amount_paid).label('total')
    ).join(FeePayment).group_by(FeeType.name).all()
    
    return render_template('fee_reports.html', 
                         monthly_data=monthly_data,
                         fee_wise_data=fee_wise_data)

@app.route('/settings')
@login_required
def settings():
    if current_user.role != 'admin':
        flash('फक्त Admin Settings access करू शकतो', 'error')
        return redirect(url_for('dashboard'))
    
    fee_types = FeeType.query.all()
    users = User.query.all()
    return render_template('fee_settings.html', fee_types=fee_types, users=users)

def open_browser_delayed():
    """Open browser after 3 seconds"""
    time.sleep(3)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened at http://localhost:5000")
    except:
        print("📍 Please open browser manually at: http://localhost:5000")

def main():
    """Main function to start the fee management system"""
    print("="*60)
    print("🏛️  संस्कृती संवर्धन मंडळ - Fee Management System")
    print("="*60)
    print()
    
    # Initialize database
    init_database()
    
    # Start browser in background
    browser_thread = threading.Thread(target=open_browser_delayed, daemon=True)
    browser_thread.start()
    
    print("💰 Fee Management System Features:")
    print("   • Student Management")
    print("   • Fee Collection with Receipt Generation")
    print("   • Multiple Payment Modes (Cash/Online)")
    print("   • Dashboard with Statistics")
    print("   • Reports and Analytics")
    print("   • Admin Settings Panel")
    print()
    print("🔑 Default Login Credentials:")
    print("   • Admin: admin / admin123")
    print("   • Table1: table1 / table123") 
    print("   • Table2: table2 / table123")
    print("   • Table3: table3 / table123")
    print()
    print("🚀 Starting server at http://localhost:5000")
    print("⚠️  Keep this window open to run the system")
    print("="*60)
    
    app.run(host='0.0.0.0', port=5000, debug=False)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Fee Management System stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        input("Press Enter to exit...")