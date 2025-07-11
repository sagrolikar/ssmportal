#!/usr/bin/env python3
"""
Direct Python runner for संस्कृती संवर्धन मंडळ Offline System v8
Alternative to run_system.bat for better compatibility
"""

import sys
import os
import subprocess
import platform

def check_python():
    """Check if Python is properly installed"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ required")
        print(f"Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} found")
    return True

def install_requirements():
    """Install required packages"""
    print("📦 Installing packages...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "-r", "requirements.txt", "--quiet"
        ])
        print("✅ Packages installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Package installation failed!")
        print("Please run manually: pip install -r requirements.txt")
        return False

def create_directories():
    """Create necessary directories"""
    print("📁 Creating directories...")
    directories = ['instance', 'uploads', 'temp_uploads']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    print("✅ Directories created!")

def main():
    """Main execution function"""
    print("\n" + "="*50)
    print("  संस्कृती संवर्धन मंडळ - Offline System v8")
    print("="*50)
    print()
    
    # Check Python version
    if not check_python():
        input("\nPress Enter to exit...")
        return
    
    # Create directories
    create_directories()
    
    # Install requirements
    if not install_requirements():
        input("\nPress Enter to exit...")
        return
    
    print("\n🚀 Starting system...")
    print("📍 URL: http://localhost:5000")
    print("🔐 Credentials: admin/admin123, scshs/scshs123, etc.")
    print("\nPress Ctrl+C to stop")
    print("-" * 50)
    
    # Import and run the application
    try:
        import organization_app
    except KeyboardInterrupt:
        print("\n\n✅ System stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()