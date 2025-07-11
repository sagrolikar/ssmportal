import os
import logging
from organization_app import app, db

# Set up logging for easier debugging
logging.basicConfig(level=logging.DEBUG)

# Create all database tables if they don't exist
with app.app_context():
    db.create_all()

# This exposes the app object for gunicorn (main:app)
# The app is now accessible as 'main:app' for deployment

if __name__ == "__main__":
    # Make sure the SQLite database directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
