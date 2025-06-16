#!/usr/bin/env python3
"""
Offline Fee Management System Setup
पूर्णपणे offline फी व्यवस्थापन सिस्टम सेटअप

This script creates a completely offline fee management system 
that works without any internet connection.
"""

import os
import sys
import sqlite3
from datetime import datetime

def create_offline_system():
    """Create completely offline system"""
    
    print("Setting up offline fee management system...")
    print("ऑफलाइन फी व्यवस्थापन सिस्टम सेटअप करत आहे...")
    
    # Create instance directory
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    instance_dir = os.path.join(BASE_DIR, 'instance')
    os.makedirs(instance_dir, exist_ok=True)
    
    # Create local database
    db_path = os.path.join(instance_dir, 'school_fees.db')
    print(f"Creating offline database: {db_path}")
    
    # Create offline configuration file
    config_content = """
# Offline Fee Management System Configuration
# No internet connection required

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = "offline_fee_management_system_2025"
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'school_fees.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # School settings
    SCHOOL_NAME = "संस्कृती संवर्धन मंडळ"
    SCHOOL_ADDRESS = "महाराष्ट्र, भारत"
    SCHOOL_CONTACT = "०१२३४५६७८९०"
    SCHOOL_EMAIL = "info@sanskruti.edu"
    SCHOOL_WEBSITE = "www.sanskruti.edu"
    
    # Upload settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'xlsx', 'xls'}
    
    # Offline mode settings
    OFFLINE_MODE = True
    SMS_OFFLINE_LOG = True
"""
    
    config_file = os.path.join(BASE_DIR, 'config_offline.py')
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    print("✓ Offline configuration created")
    print("✓ ऑफलाइन कॉन्फिगरेशन तयार केले")
    
    # Create offline run script
    run_script = """#!/usr/bin/env python3
# Offline Fee Management System Runner
# पूर्णपणे ऑफलाइन सिस्टम चालवण्यासाठी

import os
import sys
from app import app

if __name__ == '__main__':
    print("Starting offline fee management system...")
    print("ऑफलाइन फी व्यवस्थापन सिस्टम सुरू करत आहे...")
    print("System will run on: http://192.168.31.191:5000")
    print("सिस्टम चालेल: http://192.168.31.191:5000")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
"""
    
    run_file = os.path.join(BASE_DIR, 'run_offline.py')
    with open(run_file, 'w', encoding='utf-8') as f:
        f.write(run_script)
    
    print("✓ Offline run script created")
    print("✓ ऑफलाइन रन स्क्रिप्ट तयार केली")
    
    print("\nOffline system setup complete!")
    print("ऑफलाइन सिस्टम सेटअप पूर्ण!")
    print("\nTo run offline system:")
    print("ऑफलाइन सिस्टम चालवण्यासाठी:")
    print("python run_offline.py")

if __name__ == '__main__':
    create_offline_system()