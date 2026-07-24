#!/usr/bin/env python3
"""
Main entry point for SSM Management System
This file exposes the Flask app object for deployment
"""
import os
import logging

# Set up logging for easier debugging
logging.basicConfig(level=logging.DEBUG)

# Import the Flask application
try:
    # Load organizational website first (organization_app.py - primary system)
    from organization_app import app, db
    print("✅ Loaded organizational management system (organization_app.py)")
    print("🔥 ALUMNI ADVANCED SEARCH LIVE! District/Job/Mantralaya filtering enabled")
    print("📅 July 14, 2025 - Changes Applied Successfully")
except ImportError:
    try:
        # Fallback to fee management system
        from app import app, db
        print("✅ Loaded fee management system (app.py)")
    except ImportError:
        # Create a minimal Flask app if nothing else works
        from flask import Flask
        app = Flask(__name__)
        app.secret_key = os.environ.get("SESSION_SECRET", "fallback_secret")
        db = None
        print("⚠️ Created fallback Flask app")
        
        @app.route('/')
        def index():
            return "<h1>SSM Management System</h1><p>System is starting up...</p>"

# Database tables are created by organization_app's background startup thread
# (_run_startup_db_setup). Doing db.create_all() synchronously here blocked
# gunicorn worker boot in production and caused deployment healthcheck failures.
print("✅ Database initialization delegated to background startup thread")

# This exposes the app object for gunicorn (main:app)
# The app is now accessible as 'main:app' for deployment

if __name__ == "__main__":
    # Make sure the SQLite database directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
