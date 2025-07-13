#!/usr/bin/env python3
"""
संस्कृती संवर्धन मंडळ - Offline System Launcher
Complete standalone educational management system
"""

import os
import sys
import subprocess
import webbrowser
import time
import sqlite3
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Packages installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install packages. Please install manually:")
        print("pip install Flask Flask-SQLAlchemy Flask-Login openpyxl pandas")
        return False

def setup_database():
    """Setup SQLite database"""
    print("🗄️ Setting up database...")
    try:
        # Create instance directory if not exists
        os.makedirs('instance', exist_ok=True)
        
        # Create database file
        db_path = 'instance/offline_system.db'
        if not os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            conn.close()
            print("✅ Database created successfully!")
        else:
            print("✅ Database already exists!")
        return True
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False

def start_server():
    """Start the Flask application"""
    print("🚀 Starting Sanskruti Educational System...")
    print("📍 System will be available at: http://localhost:5000")
    
    try:
        # Import and run the Flask app
        from offline_organization_app import app
        
        # Auto-open browser after 2 seconds
        def open_browser():
            time.sleep(2)
            webbrowser.open('http://localhost:5000')
        
        import threading
        threading.Thread(target=open_browser, daemon=True).start()
        
        # Start Flask server
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except ImportError as e:
        print(f"❌ Failed to import application: {e}")
        print("Make sure offline_organization_app.py exists in current directory")
        return False
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
        return False

def main():
    """Main setup and launch function"""
    print("="*60)
    print("🏛️  संस्कृती संवर्धन मंडळ - Educational Management System")
    print("="*60)
    print("🔧 Starting system setup...")
    
    # Check Python version
    if sys.version_info < (3, 6):
        print("❌ Python 3.6+ required. Please upgrade Python.")
        input("Press Enter to exit...")
        return
    
    # Install requirements
    if not install_requirements():
        input("Press Enter to continue anyway...")
    
    # Setup database
    if not setup_database():
        input("Press Enter to continue anyway...")
    
    # Start server
    print("\n🏫 All 8 Departments Ready:")
    print("   • ADMIN - प्रशासन विभाग")
    print("   • SCSHS - श्री छत्रपति शिवाजी हायस्कूल") 
    print("   • SCSSV - श्री छत्रपति शाहू सैनिक विद्यालय")
    print("   • JBS - जुनियर बेसिक स्कूल")
    print("   • MES - मिलिनियम स्कूल")
    print("   • SANTHA - संस्कृती संवर्धन मंडळ")
    print("   • KVK - कृषी विज्ञान केंद्र")
    print("   • UDYAMITA - उद्यमिता विकास केंद्र")
    print("\n🌐 Opening browser in 2 seconds...")
    print("⚠️  Keep this window open to run the system")
    print("="*60)
    
    start_server()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 System stopped by user. Thank you!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        input("Press Enter to exit...")