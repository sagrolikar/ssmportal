#!/usr/bin/env python3
"""
Sanskruti Educational System - Server Startup
Run this file to start the complete system
"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

def check_python():
    """Check if Python is available"""
    try:
        import sys
        if sys.version_info >= (3, 7):
            print(f"✅ Python {sys.version} found")
            return True
        else:
            print("❌ Python 3.7+ required")
            return False
    except:
        print("❌ Python not found")
        return False

def install_requirements():
    """Install required packages"""
    requirements = [
        'flask',
        'flask-sqlalchemy', 
        'flask-login',
        'pandas',
        'openpyxl',
        'werkzeug'
    ]
    
    print("📦 Installing required packages...")
    for package in requirements:
        try:
            subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                         check=True, capture_output=True)
            print(f"✅ {package} installed")
        except subprocess.CalledProcessError:
            print(f"⚠️ Failed to install {package}")

def create_folders():
    """Create necessary folders"""
    folders = ['static', 'templates', 'instance', 'temp_uploads', 'uploads']
    for folder in folders:
        Path(folder).mkdir(exist_ok=True)
    print("📁 Folders created")

def start_server():
    """Start the Flask server"""
    print("\n🚀 Starting Sanskruti Educational System...")
    print("🌐 Server will start on: http://localhost:5000")
    print("📚 Access: शिक्षण विभाग → विद्यार्थी व्यवस्थापन → SMS शीट")
    print("💰 Access: लेखा विभाग → Fee Management")
    print("\n🔑 Login Credentials:")
    print("   Admin: admin / admin@123")
    print("   SCSHS: scshs_user / school@123")
    print("   SCSSV: scssv_user / sainik@123")
    print("\n⚠️ Press Ctrl+C to stop server")
    
    # Auto-open browser after 2 seconds
    import threading
    def open_browser():
        import time
        time.sleep(2)
        webbrowser.open('http://localhost:5000')
    
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start Flask app
    from organization_app import app
    app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == "__main__":
    print("🏫 Sanskruti Educational System Startup")
    print("=" * 50)
    
    if not check_python():
        input("Press Enter to exit...")
        sys.exit(1)
    
    install_requirements()
    create_folders()
    
    try:
        start_server()
    except KeyboardInterrupt:
        print("\n\n✅ Server stopped. Thank you!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        input("Press Enter to exit...")