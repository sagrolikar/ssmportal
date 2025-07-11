#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test startup script to debug offline system issues
"""

import sys
import os
import traceback

def test_imports():
    """Test all required imports"""
    print("🔍 Testing Python imports...")
    
    try:
        import flask
        print(f"✅ Flask: {flask.__version__}")
    except ImportError as e:
        print(f"❌ Flask import failed: {e}")
        return False
    
    try:
        import sqlalchemy
        print(f"✅ SQLAlchemy: {sqlalchemy.__version__}")
    except ImportError as e:
        print(f"❌ SQLAlchemy import failed: {e}")
        return False
    
    try:
        import pandas
        print(f"✅ Pandas: {pandas.__version__}")
    except ImportError as e:
        print(f"❌ Pandas import failed: {e}")
        return False
    
    try:
        import openpyxl
        print(f"✅ OpenPyXL: {openpyxl.__version__}")
    except ImportError as e:
        print(f"❌ OpenPyXL import failed: {e}")
        return False
    
    return True

def test_directories():
    """Test if required directories exist"""
    print("\n📁 Testing directories...")
    
    required_dirs = ['instance', 'templates', 'static', 'uploads', 'temp_uploads']
    
    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"✅ {dir_name}/")
        else:
            print(f"❌ {dir_name}/ (missing)")
            os.makedirs(dir_name, exist_ok=True)
            print(f"📁 Created {dir_name}/")

def test_flask_app():
    """Test Flask app initialization"""
    print("\n🚀 Testing Flask app...")
    
    try:
        from organization_app import app
        print("✅ Flask app imported successfully")
        
        with app.app_context():
            print("✅ Flask app context working")
            
        return True
    except Exception as e:
        print(f"❌ Flask app failed: {e}")
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("=" * 60)
    print("    संस्कृती शैक्षणिक व्यवस्थापन - Startup Test")
    print("=" * 60)
    
    # Test Python version
    print(f"🐍 Python Version: {sys.version}")
    
    # Test imports
    if not test_imports():
        print("\n❌ Import test failed. Please install required packages:")
        print("   pip install -r requirements.txt")
        return False
    
    # Test directories
    test_directories()
    
    # Test Flask app
    if not test_flask_app():
        print("\n❌ Flask app test failed.")
        return False
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED!")
    print("🚀 System should start successfully")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    success = main()
    
    if success:
        print("\n🎯 Starting main application...")
        try:
            from organization_app import app
            print("🌐 Server starting at http://localhost:5000")
            app.run(host='0.0.0.0', port=5000, debug=True)
        except Exception as e:
            print(f"❌ Server start failed: {e}")
            traceback.print_exc()
    else:
        print("\n❌ Tests failed. Please check errors above.")
    
    input("\nPress Enter to close...")