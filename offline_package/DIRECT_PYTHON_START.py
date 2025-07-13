#!/usr/bin/env python3
"""
Direct Python Startup - No batch file dependency
Starts the system directly using Python without Windows command issues
"""

import os
import sys
import sqlite3
import webbrowser
import threading
import time

def setup_environment():
    """Setup proper environment and paths"""
    print("🔧 Setting up environment...")
    
    # Add current directory to Python path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    # Set working directory
    os.chdir(current_dir)
    print(f"✅ Working directory: {current_dir}")

def create_database():
    """Create SQLite database if not exists"""
    print("🗄️ Setting up database...")
    
    try:
        # Create instance directory
        os.makedirs('instance', exist_ok=True)
        
        # Create database
        db_path = os.path.join('instance', 'organization_offline.db')
        if not os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            conn.close()
            print("✅ Database created successfully!")
        else:
            print("✅ Database already exists!")
        
        return True
    except Exception as e:
        print(f"❌ Database setup error: {e}")
        return False

def open_browser_delayed():
    """Open browser after 3 seconds"""
    time.sleep(3)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened!")
    except Exception as e:
        print(f"⚠️ Could not open browser automatically: {e}")
        print("📍 Please open browser manually at: http://localhost:5000")

def main():
    """Main startup function"""
    print("="*60)
    print("🏛️  संस्कृती संवर्धन मंडळ")
    print("    Educational Management System")
    print("="*60)
    print()
    
    # Setup environment
    setup_environment()
    
    # Create database
    if not create_database():
        print("⚠️ Database setup had issues, but continuing...")
    
    # Start browser in background
    browser_thread = threading.Thread(target=open_browser_delayed, daemon=True)
    browser_thread.start()
    
    try:
        # Import Flask app
        print("📦 Loading application...")
        from offline_organization_app import app, init_database
        
        # Initialize database with tables
        print("🔧 Initializing database tables...")
        init_database()
        print("✅ Database tables ready!")
        
        print()
        print("🏫 All 8 Departments Available:")
        print("   • ADMIN (admin/admin123)")
        print("   • SCSHS (scshs_user/scshs123)")
        print("   • SCSSV (scssv_user/scssv123)")
        print("   • JBS (jbs_user/jbs123)")
        print("   • MES (mes_user/mes123)")
        print("   • SANTHA (santha_user/santha123)")
        print("   • KVK (kvk_user/krishi123)")
        print("   • UDYAMITA (udyamita_user/business123)")
        print()
        print("🚀 Starting server at http://localhost:5000")
        print("⚠️  Keep this window open to run the system")
        print("="*60)
        
        # Start Flask application
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except ImportError as e:
        print(f"❌ Failed to import application: {e}")
        print("Make sure offline_organization_app.py exists in the same folder")
        input("Press Enter to exit...")
    except Exception as e:
        print(f"❌ Application error: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 System stopped by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        input("Press Enter to exit...")