#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick Start Script - Simplified version that stays open
"""

import sys
import os
import time

def main():
    print("=" * 60)
    print("    संस्कृती संवर्धन मंडळ - Quick Start v9")
    print("=" * 60)
    
    # Change to script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print(f"📁 Working Directory: {script_dir}")
    
    # Check Python version
    print(f"🐍 Python Version: {sys.version}")
    
    # Test imports
    print("🔍 Testing imports...")
    try:
        import flask
        print("✅ Flask imported")
    except ImportError:
        print("❌ Flask not found. Installing...")
        os.system("pip install flask")
    
    try:
        import pandas
        print("✅ Pandas imported")
    except ImportError:
        print("❌ Pandas not found. Installing...")
        os.system("pip install pandas")
    
    try:
        import openpyxl
        print("✅ OpenPyXL imported")
    except ImportError:
        print("❌ OpenPyXL not found. Installing...")
        os.system("pip install openpyxl")
    
    # Create directories
    print("📁 Creating directories...")
    for folder in ['instance', 'uploads', 'temp_uploads']:
        os.makedirs(folder, exist_ok=True)
        print(f"✅ {folder}/")
    
    print("\n🚀 Starting Flask application...")
    print("📍 URL: http://localhost:5000")
    print("👥 Login: admin / admin123")
    print("\n" + "=" * 60)
    
    try:
        # Import and run the app
        from organization_app import app
        
        # Keep console open
        import threading
        import webbrowser
        
        def open_browser():
            time.sleep(3)
            try:
                webbrowser.open('http://localhost:5000')
                print("🌐 Browser opened!")
            except:
                pass
        
        threading.Thread(target=open_browser, daemon=True).start()
        
        # Run with console staying open
        app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)
        
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n" + "=" * 60)
        print("Server session ended.")
        input("Press Enter to close...")

if __name__ == "__main__":
    main()