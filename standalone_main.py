#!/usr/bin/env python3
"""
Standalone Main Entry Point for Fee Management System
This file is designed for separate deployment of the fee management system
"""
import os
import logging

# Set up logging for easier debugging
logging.basicConfig(level=logging.DEBUG)

# Import the standalone fee management application
from standalone_fee_app import app, db

# Create all database tables if they don't exist
try:
    with app.app_context():
        db.create_all()
        print("✅ Standalone Fee Management Database initialized")
except Exception as e:
    print(f"⚠️ Database initialization failed: {e}")

# This exposes the app object for deployment (standalone_main:app)

if __name__ == "__main__":
    # Make sure the SQLite database directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Run the standalone fee management application
    print("🏢 Starting Standalone Fee Management System...")
    print("📍 Running on: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)