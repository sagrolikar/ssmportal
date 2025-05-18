import os

# Base directory of the application
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# SQLite database path
# Make sure the directory exists
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'school_fees.db')

# Configuration settings
class Config:
    SECRET_KEY = os.environ.get("SESSION_SECRET", "dev_key_for_fee_management")
    SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SCHOOL_NAME = "संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल जुनियर कॉलेज"
