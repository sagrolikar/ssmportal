#!/usr/bin/env python3
"""
Python Setup Script for Sanskruti Educational System
Windows Security workaround - Python file instead of .bat
"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

def check_python():
    """Check if Python is installed"""
    print("✅ Python found:", sys.version)
    return True

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All packages installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing packages: {e}")
        return False

def create_database():
    """Initialize SQLite database"""
    print("🗄️ Creating database...")
    try:
        # Import and run the app to create database
        sys.path.insert(0, os.getcwd())
        from offline_organization_app import create_tables
        create_tables()
        print("✅ Database created successfully!")
        return True
    except Exception as e:
        print(f"❌ Error creating database: {e}")
        return False

def main():
    """Main setup function"""
    print("🏛️ संस्कृती संवर्धन मंडळ - Offline System Setup")
    print("=" * 50)
    
    # Check Python
    if not check_python():
        return False
    
    # Install requirements
    if not install_requirements():
        return False
    
    # Create database
    if not create_database():
        return False
    
    print("=" * 50)
    print("✅ Setup completed successfully!")
    print("🚀 Run 'python run_offline.py' to start the system")
    print("🌐 System will open at http://localhost:5000")
    print("=" * 50)
    
    return True

if __name__ == "__main__":
    main()
    input("Press Enter to continue...")