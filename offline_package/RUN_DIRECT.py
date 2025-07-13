#!/usr/bin/env python3
"""
Direct Run Script - No Installation Required
Complete Standalone System for Sanskruti Educational System
"""

import os
import sys
import sqlite3
import time
import threading
import webbrowser
import subprocess

def check_and_install_flask():
    """Check and install Flask if needed"""
    try:
        import flask
        import flask_login
        print("✅ Flask already installed")
        return True
    except ImportError:
        print("📦 Installing Flask...")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'flask', 'flask-login'])
            print("✅ Flask installed successfully")
            return True
        except:
            print("❌ Could not install Flask automatically")
            print("💡 Please run: pip install flask flask-login")
            return False

def create_database():
    """Create complete database with all tables"""
    db_path = 'organization_system.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Users table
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
        
        # Departments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dept_code TEXT UNIQUE NOT NULL,
                dept_name TEXT NOT NULL,
                description TEXT
            )
        ''')
        
        # Announcements table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                department TEXT,
                created_date TEXT,
                priority TEXT DEFAULT 'normal'
            )
        ''')
        
        # Students table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE,
                name TEXT NOT NULL,
                class_name TEXT,
                division TEXT,
                department TEXT,
                roll_number TEXT,
                mobile TEXT,
                father_name TEXT,
                village TEXT,
                year INTEGER DEFAULT 2024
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
        
        # Insert sample announcements
        announcements_data = [
            ('स्वागत', 'संस्कृती संवर्धन मंडळ व्यवस्थापन प्रणालीमध्ये आपले स्वागत आहे', 'ALL', '2024-07-13', 'high'),
            ('KVK कार्यक्रम', 'नवीन शेतकरी प्रशिक्षण कार्यक्रम सुरू', 'KVK', '2024-07-13', 'normal'),
            ('उद्यमिता योजना', 'व्यवसायिक मार्गदर्शन सत्र उपलब्ध', 'UDYAMITA', '2024-07-13', 'normal')
        ]
        
        for ann_data in announcements_data:
            cursor.execute('''
                INSERT OR IGNORE INTO announcements (title, content, department, created_date, priority)
                VALUES (?, ?, ?, ?, ?)
            ''', ann_data)
        
        conn.commit()
        conn.close()
        print("✅ Database created with all tables and data")
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def open_browser():
    """Open browser after delay"""
    time.sleep(2)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened automatically")
    except:
        print("📱 Please open: http://localhost:5000")

def main():
    """Main execution function"""
    print("🏛️ संस्कृती संवर्धन मंडळ - Management System")
    print("=" * 60)
    
    # Check Python version
    print(f"✅ Python {sys.version.split()[0]} detected")
    
    # Install Flask if needed
    if not check_and_install_flask():
        input("Press Enter to exit...")
        return
    
    # Create database
    if not create_database():
        input("Press Enter to exit...")
        return
    
    # Start browser thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Import and start Flask app
    try:
        print("🚀 Starting Flask server...")
        print("🔐 Login Credentials:")
        print("   KVK: kvk_user / krishi@123")
        print("   उद्यमिता: udyamita_user / business@123")
        print("   Admin: admin / admin@123")
        print("=" * 60)
        print("⏹️ Press Ctrl+C to stop")
        print("=" * 60)
        
        # Update database path in offline app
        os.environ['DATABASE_PATH'] = 'organization_system.db'
        
        from offline_organization_app import app
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except KeyboardInterrupt:
        print("\n⏹️ System stopped")
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Check if all files are in the same folder")
    
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()