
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
