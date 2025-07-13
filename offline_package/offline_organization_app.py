#!/usr/bin/env python3
"""
Offline Organization Management System
Complete standalone version for PC deployment
"""

import os
import sys
import json
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file, abort
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import pandas as pd
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
import logging
import webbrowser
import threading
import time

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = 'offline_organization_system_secret_key_2025'

# Configure SQLite Database
DB_PATH = os.path.join(os.path.dirname(__file__), 'organization_offline.db')
app.config['DATABASE'] = DB_PATH
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username, password_hash, full_name, department, role):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.full_name = full_name
        self.department = department
        self.role = role

class Department:
    def __init__(self, code, name, marathi_name, description=None, established_year=None, 
                 head_name=None, contact_number=None, email=None):
        self.code = code
        self.name = name
        self.marathi_name = marathi_name
        self.description = description
        self.established_year = established_year
        self.head_name = head_name
        self.contact_number = contact_number
        self.email = email

def init_database():
    """Initialize SQLite database with all required tables"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            department TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Departments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            marathi_name TEXT NOT NULL,
            description TEXT,
            established_year INTEGER,
            head_name TEXT,
            contact_number TEXT,
            email TEXT
        )
    ''')
    
    # Students table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT,
            gr_no TEXT,
            student_id TEXT UNIQUE,
            marathi_name TEXT NOT NULL,
            english_name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            division TEXT,
            father_name TEXT,
            mother_name TEXT,
            mobile TEXT,
            address TEXT,
            village TEXT,
            caste TEXT,
            birth_date TEXT,
            aadhar_no TEXT,
            bank_account TEXT,
            ifsc_code TEXT,
            fee_amount REAL DEFAULT 0,
            department TEXT NOT NULL,
            year INTEGER DEFAULT 2025,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Announcements table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            department TEXT,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Demands table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS demands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department TEXT NOT NULL,
            item_name TEXT NOT NULL,
            estimated_cost REAL,
            item_usage TEXT,
            status TEXT DEFAULT 'प्रलंबित',
            priority TEXT DEFAULT 'मध्यम',
            requester TEXT,
            request_date TEXT,
            contractor TEXT,
            required_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Stock items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department TEXT NOT NULL,
            item_name TEXT NOT NULL,
            category TEXT,
            quantity INTEGER DEFAULT 0,
            unit TEXT,
            rate_per_unit REAL DEFAULT 0,
            total_value REAL DEFAULT 0,
            supplier_name TEXT,
            status TEXT DEFAULT 'उपलब्ध',
            location TEXT,
            remarks TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # Create default users if they don't exist
    create_default_users(cursor)
    create_default_departments(cursor)
    create_sample_data(cursor)
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")

def create_default_users(cursor):
    """Create default users for all departments"""
    default_users = [
        ('admin', 'admin@123', 'Admin User', 'ADMIN', 'admin'),
        ('scshs_user', 'school@123', 'SCSHS User', 'SCSHS', 'user'),
        ('scssv_user', 'sainik@123', 'SCSSV User', 'SCSSV', 'user'),
        ('jbs_user', 'junior@123', 'JBS User', 'JBS', 'user'),
        ('mes_user', 'millenium@123', 'MES User', 'MES', 'user'),
        ('santha_user', 'cultural@123', 'SANTHA User', 'SANTHA', 'user'),
        ('kvk_user', 'krishi@123', 'KVK User', 'KVK', 'user'),
        ('udyamita_user', 'business@123', 'Udyamita User', 'UDYAMITA', 'user'),
    ]
    
    for username, password, full_name, department, role in default_users:
        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
        if not cursor.fetchone():
            password_hash = generate_password_hash(password)
            cursor.execute('''
                INSERT INTO users (username, password_hash, full_name, department, role)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, password_hash, full_name, department, role))

def create_default_departments(cursor):
    """Create default departments"""
    departments = [
        ('ADMIN', 'Administration Department', 'प्रशासन विभाग', 'केंद्रीय प्रशासन आणि व्यवस्थापन'),
        ('SCSHS', 'Shri Chhatrapati Shivaji High School', 'श्री छत्रपति शिवाजी हायस्कूल', 'माध्यमिक शिक्षण संस्था'),
        ('SCSSV', 'Shri Chhatrapati Shahu Sainik Vidyalaya', 'श्री छत्रपति शाहू सैनिक विद्यालय', 'सैनिक शिक्षण संस्था'),
        ('JBS', 'Shri Chhatrapati Shivaji Junior Basic School', 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'प्राथमिक शिक्षण संस्था'),
        ('MES', 'Millennium School', 'मिलिनियम स्कूल', 'आधुनिक शिक्षण संस्था'),
        ('SANTHA', 'Sanskruti Samvardhan Mandal - Santha', 'संस्कृती संवर्धन मंडळ - संस्था', 'सांस्कृतिक संवर्धन विभाग'),
        ('KVK', 'Krishi Vigyan Kendra', 'कृषी विज्ञान केंद्र', 'कृषी संशोधन आणि प्रशिक्षण केंद्र'),
        ('UDYAMITA', 'Udyamita Vikas Kendra', 'उद्यमिता विकास केंद्र', 'व्यवसायिक प्रशिक्षण आणि उद्योग विकास केंद्र'),
    ]
    
    for code, name, marathi_name, description in departments:
        cursor.execute('SELECT code FROM departments WHERE code = ?', (code,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO departments (code, name, marathi_name, description, established_year)
                VALUES (?, ?, ?, ?, ?)
            ''', (code, name, marathi_name, description, 1995))

def create_sample_data(cursor):
    """Create sample announcements and other data"""
    # Sample announcements
    announcements = [
        ('वार्षिक दिवस कार्यक्रम', 'संस्थेचा वार्षिक दिवस 15 ऑगस्ट रोजी साजरा केला जाईल. सर्व विभागांना सहभागी होण्याची विनंती.', 'ADMIN'),
        ('कृषी प्रशिक्षण कार्यक्रम', 'शेतकऱ्यांसाठी विनामूल्य प्रशिक्षण कार्यक्रम 20 ऑगस्ट पासून सुरू होणार.', 'KVK'),
        ('उद्यमिता विकास कार्यशाळा', 'व्यवसाय विकासासाठी विशेष कार्यशाळा 25 ऑगस्ट रोजी आयोजित केली जाईल.', 'UDYAMITA'),
    ]
    
    for title, content, department in announcements:
        cursor.execute('SELECT id FROM announcements WHERE title = ?', (title,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO announcements (title, content, department, created_by)
                VALUES (?, ?, ?, ?)
            ''', (title, content, department, 'admin'))

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data:
        return User(user_data[0], user_data[1], user_data[2], user_data[3], user_data[4], user_data[5])
    return None

def get_department_by_code(dept_code):
    """Get department information by code"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM departments WHERE code = ?', (dept_code,))
    dept_data = cursor.fetchone()
    conn.close()
    
    if dept_data:
        return Department(dept_data[0], dept_data[1], dept_data[2], dept_data[3], 
                         dept_data[4], dept_data[5], dept_data[6], dept_data[7])
    return None

@app.route('/')
def index():
    """Homepage with department listing"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM departments ORDER BY code')
    departments = cursor.fetchall()
    
    # Get recent announcements
    cursor.execute('''
        SELECT title, content, department, created_at 
        FROM announcements 
        WHERE is_active = 1 
        ORDER BY created_at DESC 
        LIMIT 5
    ''')
    announcements = cursor.fetchall()
    conn.close()
    
    return render_template('organization_index.html', 
                         departments=departments, 
                         announcements=announcements)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data[2], password):
            user = User(user_data[0], user_data[1], user_data[2], user_data[3], user_data[4], user_data[5])
            login_user(user)
            flash(f'स्वागत {user.full_name}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('चुकीचे वापरकर्त्याचे नाव किंवा पासवर्ड!', 'error')
    
    return render_template('organization_login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('तुम्ही यशस्वीरीत्या लॉगआउट झाला आहात.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard for logged-in users"""
    department = get_department_by_code(current_user.department)
    
    # Get department-specific statistics
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get student count for this department
    cursor.execute('SELECT COUNT(*) FROM students WHERE department = ?', (current_user.department,))
    student_count = cursor.fetchone()[0]
    
    # Get announcements for this department
    cursor.execute('''
        SELECT title, content, created_at 
        FROM announcements 
        WHERE (department = ? OR department = 'ADMIN') AND is_active = 1 
        ORDER BY created_at DESC 
        LIMIT 3
    ''', (current_user.department,))
    announcements = cursor.fetchall()
    
    conn.close()
    
    return render_template('simple_org_dashboard.html', 
                         user=current_user, 
                         department=department,
                         student_count=student_count,
                         announcements=announcements)

@app.route('/kvk-direct')
def kvk_direct():
    """Direct access to KVK dashboard"""
    # Auto-login as KVK user
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', ('kvk_user',))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data:
        user = User(user_data[0], user_data[1], user_data[2], user_data[3], user_data[4], user_data[5])
        login_user(user)
        flash('KVK डॅशबोर्डमध्ये स्वागत!', 'success')
        return redirect(url_for('dashboard'))
    
    return redirect(url_for('login'))

# Additional routes can be added here as needed...

def create_tables():
    """Create database tables"""
    try:
        init_database()
        print("Database tables created successfully!")
        return True
    except Exception as e:
        print(f"Error creating database: {e}")
        return False

def open_browser():
    """Open web browser after a short delay"""
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    print("🌟 संस्कृती संवर्धन मंडळ - Offline Organization Management System")
    print("=" * 60)
    
    # Initialize database
    init_database()
    
    # Start browser in a separate thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    print("🚀 Starting server on http://localhost:5000")
    print("🌐 Browser will open automatically...")
    print("=" * 60)
    
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)