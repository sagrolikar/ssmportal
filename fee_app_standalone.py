#!/usr/bin/env python3
"""
Standalone Fee Management App - Runs on separate port for organizational integration
"""
import os
import sys
import logging
from app import app, db

# Set up logging
logging.basicConfig(level=logging.DEBUG)

def run_fee_app():
    """Run fee management app on port 5001"""
    print("🏢 Starting Fee Management System...")
    print("📍 Running on: http://localhost:5001")
    print("🔗 Access from organization: http://localhost:5000/fee-portal")
    
    # Make sure database exists
    os.makedirs('instance', exist_ok=True)
    
    # Create all database tables
    with app.app_context():
        db.create_all()
        print("✅ Database initialized")
    
    # Run fee management app on port 5001
    app.run(host='0.0.0.0', port=5001, debug=True)

if __name__ == "__main__":
    run_fee_app()