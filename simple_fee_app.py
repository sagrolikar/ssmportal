#!/usr/bin/env python3
"""
Simple Fee Management App with Organizational Integration
Direct access without SQLAlchemy conflicts
"""

import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

# Simple app for fee management
simple_app = Flask(__name__)
simple_app.secret_key = os.environ.get("SESSION_SECRET", "fee_secret_key")

# Simple in-memory data storage for demo
USERS = {
    'admin': {'password': generate_password_hash('admin123'), 'table': 'Admin', 'is_admin': True},
    'table1': {'password': generate_password_hash('table1'), 'table': 'Table1', 'is_admin': False},
    'table2': {'password': generate_password_hash('table2'), 'table': 'Table2', 'is_admin': False},
    'table3': {'password': generate_password_hash('table3'), 'table': 'Table3', 'is_admin': False}
}

# Sample data
STUDENTS = [
    {'id': 1, 'name': 'राहुल शर्मा', 'class': '10', 'division': 'अ', 'admission_no': 'A001'},
    {'id': 2, 'name': 'प्रिया पाटील', 'class': '9', 'division': 'ब', 'admission_no': 'A002'},
    {'id': 3, 'name': 'अमित देसाई', 'class': '11', 'division': 'अ', 'admission_no': 'A003'}
]

FEE_TYPES = [
    {'id': 1, 'name': 'मासिक शुल्क', 'amount': 500.0, 'category': 'नियमित फी'},
    {'id': 2, 'name': 'वार्षिक शुल्क', 'amount': 2000.0, 'category': 'नियमित फी'},
    {'id': 3, 'name': 'खेळ शुल्क', 'amount': 300.0, 'category': 'पॅकेज फी'}
]

RECEIPTS = []

def is_logged_in():
    """Check if user is logged in"""
    return 'user_id' in session

def get_current_user():
    """Get current logged in user"""
    if is_logged_in():
        return session.get('user_id')
    return None

@simple_app.route('/')
def index():
    """Main dashboard"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    user_id = get_current_user()
    user_data = USERS.get(user_id, {})
    
    # Dashboard stats
    total_students = len(STUDENTS)
    total_receipts = len(RECEIPTS)
    total_collection = sum(r.get('amount', 0) for r in RECEIPTS)
    
    return render_template('simple_fee_dashboard.html', 
                         user=user_id, 
                         user_data=user_data,
                         total_students=total_students,
                         total_receipts=total_receipts,
                         total_collection=total_collection)

@simple_app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username in USERS and check_password_hash(USERS[username]['password'], password):
            session['user_id'] = username
            session['table_name'] = USERS[username]['table']
            flash(f'✅ {username} successfully logged in!', 'success')
            return redirect(url_for('index'))
        else:
            flash('❌ Invalid credentials', 'error')
    
    return render_template('simple_fee_login.html')

@simple_app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

@simple_app.route('/students')
def students():
    """Student management"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('simple_fee_students.html', students=STUDENTS)

@simple_app.route('/collection')
def collection():
    """Fee collection"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('simple_fee_collection.html', 
                         students=STUDENTS, 
                         fee_types=FEE_TYPES)

@simple_app.route('/collect_fee', methods=['POST'])
def collect_fee():
    """Process fee collection"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    try:
        student_id = int(request.form.get('student_id'))
        fee_type_id = int(request.form.get('fee_type_id'))
        amount = float(request.form.get('amount'))
        payment_mode = request.form.get('payment_mode')
        
        # Find student and fee type
        student = next((s for s in STUDENTS if s['id'] == student_id), None)
        fee_type = next((f for f in FEE_TYPES if f['id'] == fee_type_id), None)
        
        if student and fee_type:
            # Create receipt
            receipt = {
                'id': len(RECEIPTS) + 1,
                'student_id': student_id,
                'student_name': student['name'],
                'fee_type': fee_type['name'],
                'amount': amount,
                'payment_mode': payment_mode,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'collected_by': get_current_user()
            }
            
            RECEIPTS.append(receipt)
            flash(f'✅ Fee collected: ₹{amount} from {student["name"]}', 'success')
        else:
            flash('❌ Invalid student or fee type', 'error')
            
    except Exception as e:
        flash(f'❌ Error collecting fee: {str(e)}', 'error')
    
    return redirect(url_for('collection'))

@simple_app.route('/reports')
def reports():
    """Fee reports"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    return render_template('simple_fee_reports.html', receipts=RECEIPTS)

@simple_app.route('/settings')
def settings():
    """Settings page (admin only)"""
    if not is_logged_in():
        return redirect(url_for('login'))
    
    user_id = get_current_user()
    if not USERS.get(user_id, {}).get('is_admin', False):
        flash('❌ Admin access required', 'error')
        return redirect(url_for('index'))
    
    return render_template('simple_fee_settings.html', 
                         fee_types=FEE_TYPES,
                         users=USERS)

if __name__ == '__main__':
    simple_app.run(host='0.0.0.0', port=5001, debug=True)