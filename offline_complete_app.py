#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete Offline Sanskruti Educational Management System
July 15, 2025 - Crash Prevention Version
"""

import os
import sys
import sqlite3
import logging
from datetime import datetime
import webbrowser
import threading
import time

# Flask imports
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask import send_from_directory, abort, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'sanskruti_offline_secret_key_2025'

# Configure logging
logging.basicConfig(level=logging.INFO)

# Database setup
def init_database():
    """Initialize SQLite database with all required tables"""
    try:
        conn = sqlite3.connect('sanskruti_educational.db')
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                department TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create students table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                class TEXT NOT NULL,
                division TEXT,
                department TEXT NOT NULL,
                room TEXT,
                mobile TEXT,
                father_name TEXT,
                village TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create stock_items table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department TEXT NOT NULL,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER DEFAULT 0,
                unit TEXT,
                price REAL,
                supplier TEXT,
                status TEXT DEFAULT 'उपलब्ध',
                location TEXT,
                remarks TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create distributions table for hostel items
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS distributions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                size TEXT,
                distribution_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                distributor TEXT,
                remarks TEXT
            )
        ''')
        
        # Insert default users
        default_users = [
            ('admin', generate_password_hash('admin123'), 'ADMIN'),
            ('scshs', generate_password_hash('scshs123'), 'SCSHS'),
            ('scssv', generate_password_hash('scssv123'), 'SCSSV'),
            ('jbs', generate_password_hash('jbs123'), 'JBS'),
            ('mes', generate_password_hash('mes123'), 'MES'),
            ('santha', generate_password_hash('santha123'), 'SANTHA'),
            ('kvk', generate_password_hash('krishi123'), 'KVK'),
            ('udyamita', generate_password_hash('business123'), 'UDYAMITA')
        ]
        
        for username, password_hash, department in default_users:
            cursor.execute('''
                INSERT OR IGNORE INTO users (username, password_hash, department)
                VALUES (?, ?, ?)
            ''', (username, password_hash, department))
        
        # Insert demo students for SCSSV hostel
        demo_students = [
            ('S001', 'राहुल शर्मा', '8th', 'A', 'SCSSV', 'Room-1', '9876543210', 'सुरेश शर्मा', 'नांदेड'),
            ('S002', 'प्रिया पाटील', '9th', 'B', 'SCSSV', 'Room-2', '9876543211', 'राज पाटील', 'बीड'),
            ('S003', 'अमित जोशी', '10th', 'A', 'SCSSV', 'Room-1', '9876543212', 'विकास जोशी', 'लातूर'),
            ('S004', 'स्नेहा देशमुख', '11th', 'C', 'SCSSV', 'Room-3', '9876543213', 'अनिल देशमुख', 'उस्मानाबाद'),
            ('S005', 'विकास राणे', '12th', 'B', 'SCSSV', 'Room-4', '9876543214', 'संजय राणे', 'परभणी'),
            ('S006', 'आदित्य शिंदे', '8th', 'B', 'SCSSV', 'Room-2', '9876543215', 'प्रकाश शिंदे', 'हिंगोली'),
            ('S007', 'पूजा कुलकर्णी', '9th', 'A', 'SCSSV', 'Room-3', '9876543216', 'रमेश कुलकर्णी', 'जालना'),
            ('S008', 'संकेत जाधव', '10th', 'C', 'SCSSV', 'Room-4', '9876543217', 'सुनील जाधव', 'औरंगाबाद'),
            ('S009', 'अर्जुन महाजन', '8th', 'A', 'SCSSV', 'Room-3', '9876543218', 'दिनेश महाजन', 'नांदेड'),
            ('S010', 'सुनीता गायकवाड', '9th', 'C', 'SCSSV', 'Room-1', '9876543219', 'रविंद्र गायकवाड', 'बीड'),
            ('S011', 'मयूर सोनवणे', '10th', 'B', 'SCSSV', 'Room-2', '9876543220', 'आशोक सोनवणे', 'लातूर'),
            ('S012', 'रूपाली खोसे', '11th', 'A', 'SCSSV', 'Room-4', '9876543221', 'महेश खोसे', 'उस्मानाबाद'),
            ('S013', 'दीपक कुलकर्णी', '12th', 'C', 'SCSSV', 'Room-1', '9876543222', 'संतोष कुलकर्णी', 'परभणी'),
            ('S014', 'कविता राऊत', '8th', 'C', 'SCSSV', 'Room-4', '9876543223', 'उदय राऊत', 'हिंगोली'),
            ('S015', 'साई पाटील', '9th', 'B', 'SCSSV', 'Room-1', '9876543224', 'मनोज पाटील', 'जालना'),
            ('S016', 'प्रणव जोशी', '10th', 'A', 'SCSSV', 'Room-3', '9876543225', 'अजय जोशी', 'औरंगाबाद'),
            ('S017', 'शिल्पा मोरे', '11th', 'B', 'SCSSV', 'Room-2', '9876543226', 'सचिन मोरे', 'नांदेड'),
            ('S018', 'गणेश देशपांडे', '12th', 'A', 'SCSSV', 'Room-3', '9876543227', 'नरेंद्र देशपांडे', 'बीड')
        ]
        
        for student_data in demo_students:
            cursor.execute('''
                INSERT OR IGNORE INTO students 
                (student_id, name, class, division, department, room, mobile, father_name, village)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', student_data)
        
        conn.commit()
        conn.close()
        print("✅ Database initialized successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database initialization error: {e}")
        return False

# Routes
@app.route('/')
def index():
    """Homepage with department login"""
    return render_template('offline_index.html')

@app.route('/login', methods=['POST'])
def login():
    """Handle department login"""
    try:
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('कृपया username आणि password द्या', 'error')
            return redirect(url_for('index'))
        
        conn = sqlite3.connect('sanskruti_educational.db')
        cursor = conn.cursor()
        cursor.execute('SELECT id, password_hash, department FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[1], password):
            session['user_id'] = user[0]
            session['username'] = username
            session['department'] = user[2]
            flash(f'Welcome to {user[2]} department!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'error')
            return redirect(url_for('index'))
            
    except Exception as e:
        print(f"Login error: {e}")
        flash('Login error occurred', 'error')
        return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    """Department dashboard"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    department = session.get('department')
    return render_template('offline_dashboard.html', department=department)

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('Successfully logged out', 'info')
    return redirect(url_for('index'))

@app.route('/students')
def students():
    """Student management for SCSSV hostel"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    department = session.get('department')
    
    try:
        conn = sqlite3.connect('sanskruti_educational.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT student_id, name, class, division, room, mobile, father_name, village
            FROM students 
            WHERE department = ?
            ORDER BY class, name
        ''', (department,))
        students = cursor.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'students': [
                {
                    'id': s[0], 'name': s[1], 'class': s[2], 
                    'division': s[3], 'room': s[4], 'mobile': s[5],
                    'father_name': s[6], 'village': s[7]
                } for s in students
            ]
        })
        
    except Exception as e:
        print(f"Students fetch error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/distribute-item', methods=['POST'])
def distribute_item():
    """Distribute hostel item to student"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        item_name = data.get('item_name')
        quantity = data.get('quantity', 1)
        size = data.get('size', '')
        
        conn = sqlite3.connect('sanskruti_educational.db')
        cursor = conn.cursor()
        
        # Record distribution
        cursor.execute('''
            INSERT INTO distributions (student_id, item_name, quantity, size, distributor)
            VALUES (?, ?, ?, ?, ?)
        ''', (student_id, item_name, quantity, size, session.get('username')))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'{item_name} ({quantity}) successfully distributed to {student_id}'
        })
        
    except Exception as e:
        print(f"Distribution error: {e}")
        return jsonify({'success': False, 'error': str(e)})

def open_browser():
    """Open browser after app starts"""
    time.sleep(1.5)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened automatically")
    except:
        print("❌ Could not open browser automatically")
        print("📌 Manual URL: http://localhost:5000")

if __name__ == '__main__':
    print("🚀 Starting Sanskruti Educational Management System...")
    print("📅 July 15, 2025 - Offline Crash Prevention Version")
    
    # Initialize database
    if init_database():
        print("🎯 System ready!")
        
        # Start browser in separate thread
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
        
        # Start Flask app
        try:
            app.run(host='127.0.0.1', port=5000, debug=False, threaded=True)
        except Exception as e:
            print(f"❌ Server error: {e}")
            input("Press Enter to exit...")
    else:
        print("❌ Failed to initialize database")
        input("Press Enter to exit...")