import os
import logging
from app import app, db
from school_api import register_school_api

# Set up logging for easier debugging
logging.basicConfig(level=logging.DEBUG)

# Add school update functionality
app = register_school_api(app)

if __name__ == "__main__":
    # Make sure the SQLite database directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Create all database tables if they don't exist
    with app.app_context():
        db.create_all()
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
