import os
import json

# Base directory of the application
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# SQLite database path
# Make sure the directory exists
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'school_fees.db')

# Make sure uploads directory exists
UPLOADS_DIR = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOADS_DIR, exist_ok=True)

# School settings file path
SCHOOL_SETTINGS_FILE = os.path.join(BASE_DIR, 'instance', 'school_settings.json')

# Default school settings
DEFAULT_SCHOOL_SETTINGS = {
    "name": "संस्कृति संवर्धन मंडळ शारदानगर सगरोळी ता. बिलोली जिल्हा नांदेड पिन -431731",
    "logo": None,
    "address": "शारदानगर सगरोळी ता. बिलोली जिल्हा नांदेड पिन -431731",
    "contact": "9923677624",
    "established": "",
    "website": "www.ssmandal.net",
    "email": "hmsagoli@gmail.com,admin@ssmandal.net"
}

# Load or create school settings
def load_school_settings():
    if os.path.exists(SCHOOL_SETTINGS_FILE):
        try:
            with open(SCHOOL_SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            # If file reading fails, use default settings
            return DEFAULT_SCHOOL_SETTINGS
    else:
        # Create settings file with default values
        with open(SCHOOL_SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_SCHOOL_SETTINGS, f, ensure_ascii=False, indent=4)
        return DEFAULT_SCHOOL_SETTINGS

# Save school settings
def save_school_settings(settings):
    with open(SCHOOL_SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, ensure_ascii=False, indent=4)

# Load settings
SCHOOL_SETTINGS = load_school_settings()

# Configuration settings
class Config:
    SECRET_KEY = os.environ.get("SESSION_SECRET", "dev_key_for_fee_management")
    SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # School information
    SCHOOL_NAME = SCHOOL_SETTINGS.get("name", DEFAULT_SCHOOL_SETTINGS["name"])
    SCHOOL_LOGO = SCHOOL_SETTINGS.get("logo", None)
    SCHOOL_ADDRESS = SCHOOL_SETTINGS.get("address", "")
    SCHOOL_CONTACT = SCHOOL_SETTINGS.get("contact", "")
    SCHOOL_ESTABLISHED = SCHOOL_SETTINGS.get("established", "")
    SCHOOL_WEBSITE = SCHOOL_SETTINGS.get("website", DEFAULT_SCHOOL_SETTINGS["website"])
    SCHOOL_EMAIL = SCHOOL_SETTINGS.get("email", DEFAULT_SCHOOL_SETTINGS["email"])
    
    # Upload settings
    UPLOAD_FOLDER = UPLOADS_DIR
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
