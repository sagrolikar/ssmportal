#!/usr/bin/env python3
"""
Simplified Start Script for Sanskruti Educational System
Direct execution without complex setup
"""

import os
import sys
import sqlite3
import time
import threading
import webbrowser

# Add current directory to Python path
sys.path.insert(0, os.getcwd())

def create_simple_database():
    """Create a simple database with required tables"""
    db_path = 'organization_offline.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT,
                department TEXT,
                role TEXT DEFAULT 'user'
            )
        ''')
        
        # Insert default users
        users_data = [
            ('admin', 'admin@123', 'Administrator', 'ADMIN', 'admin'),
            ('scshs_user', 'school@123', 'SCSHS User', 'SCSHS', 'user'),
            ('scssv_user', 'sainik@123', 'SCSSV User', 'SCSSV', 'user'),
            ('jbs_user', 'junior@123', 'JBS User', 'JBS', 'user'),
            ('mes_user', 'millenium@123', 'MES User', 'MES', 'user'),
            ('santha_user', 'cultural@123', 'SANTHA User', 'SANTHA', 'user'),
            ('kvk_user', 'krishi@123', 'KVK User', 'KVK', 'user'),
            ('udyamita_user', 'business@123', 'उद्यमिता User', 'UDYAMITA', 'user')
        ]
        
        for user_data in users_data:
            cursor.execute('''
                INSERT OR IGNORE INTO users (username, password, full_name, department, role)
                VALUES (?, ?, ?, ?, ?)
            ''', user_data)
        
        # Create departments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dept_code TEXT UNIQUE NOT NULL,
                dept_name TEXT NOT NULL,
                description TEXT
            )
        ''')
        
        # Insert departments
        departments_data = [
            ('ADMIN', 'प्रशासन विभाग', 'Administration Department'),
            ('SCSHS', 'श्री छत्रपति शिवाजी हायस्कूल', 'Shri Chhatrapati Shivaji High School'),
            ('SCSSV', 'श्री छत्रपति शाहू सैनिक विद्यालय', 'Shri Chhatrapati Shahu Sainik Vidyalaya'),
            ('JBS', 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'Shri Chhatrapati Shivaji Junior Basic School'),
            ('MES', 'मिलिनियम स्कूल', 'Millennium School'),
            ('SANTHA', 'संस्कृती संवर्धन मंडळ - संस्था', 'Cultural Development Organization'),
            ('KVK', 'कृषी विज्ञान केंद्र', 'Agricultural Science Center'),
            ('UDYAMITA', 'उद्यमिता विकास केंद्र', 'Entrepreneurship Development Center')
        ]
        
        for dept_data in departments_data:
            cursor.execute('''
                INSERT OR IGNORE INTO departments (dept_code, dept_name, description)
                VALUES (?, ?, ?)
            ''', dept_data)
        
        conn.commit()
        conn.close()
        print("✅ Database created successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def open_browser():
    """Open browser after delay"""
    time.sleep(3)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened at http://localhost:5000")
    except:
        print("📱 Please open browser manually: http://localhost:5000")

def main():
    """Main function"""
    print("🏛️ संस्कृती संवर्धन मंडळ - Starting System")
    print("=" * 50)
    
    # Create database
    if not create_simple_database():
        print("❌ Database setup failed")
        return
    
    # Install requirements if needed
    try:
        import flask
        import flask_login
    except ImportError:
        print("📦 Installing Flask...")
        os.system('pip install flask flask-login')
    
    # Start browser thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start Flask app
    try:
        print("🚀 Starting server...")
        print("🔐 Login Credentials:")
        print("   KVK: kvk_user / krishi@123")
        print("   उद्यमिता: udyamita_user / business@123")
        print("   Admin: admin / admin@123")
        print("=" * 50)
        
        from offline_organization_app import app
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except Exception as e:
        print(f"❌ Server error: {e}")
        print("💡 Try: pip install flask flask-login")

if __name__ == "__main__":
    main()