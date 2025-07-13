#!/usr/bin/env python3
"""
Python Run Script for Sanskruti Educational System
Windows Security workaround - Python file instead of .bat
"""

import os
import sys
import time
import threading
import webbrowser
from pathlib import Path

def open_browser():
    """Open browser after 3 seconds"""
    time.sleep(3)
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Browser opened automatically")
    except Exception as e:
        print(f"⚠️ Could not open browser automatically: {e}")
        print("📱 Please manually open: http://localhost:5000")

def main():
    """Main run function"""
    print("🏛️ संस्कृती संवर्धन मंडळ - Starting System")
    print("=" * 50)
    
    # Set up path
    sys.path.insert(0, os.getcwd())
    
    # Start browser in background
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    try:
        print("🚀 Starting Flask application...")
        print("🌐 System will be available at: http://localhost:5000")
        print("🔐 Login Credentials:")
        print("   KVK: kvk_user / krishi@123")
        print("   उद्यमिता: udyamita_user / business@123")
        print("   Admin: admin / admin@123")
        print("=" * 50)
        print("⏹️ Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Import and run the Flask app
        from offline_organization_app import app
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except KeyboardInterrupt:
        print("\n⏹️ Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        print("💡 Try running 'python setup_offline.py' first")

if __name__ == "__main__":
    main()