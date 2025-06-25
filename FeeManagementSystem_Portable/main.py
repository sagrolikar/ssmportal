import os
import logging
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import webbrowser
import time
import threading
from app import app

def open_browser():
    """Open browser after server starts"""
    time.sleep(2)
    try:
        webbrowser.open('http://localhost:5000')
        print("✓ Browser opened automatically")
    except Exception as e:
        print(f"Could not open browser automatically: {e}")
        print("Please manually open: http://localhost:5000")

if __name__ == '__main__':
    print("\n" + "="*60)
    print("   संस्कृती संवर्धन मंडळ - फी व्यवस्थापन सिस्टम")
    print("   Fee Management System")
    print("="*60)
    print("Starting server on http://localhost:5000")
    print("Default Login: Admin=admin123, Tables=123")
    print("="*60)
    
    # Start browser in separate thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start Flask app
    try:
        app.run(host='127.0.0.1', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n\nShutting down server. Thank you!")
    except Exception as e:
        print(f"\nError starting server: {e}")
        input("Press Enter to exit..."), db

# Set up logging for easier debugging
logging.basicConfig(level=logging.DEBUG)

if __name__ == "__main__":
    # Make sure the SQLite database directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Create all database tables if they don't exist
    with app.app_context():
        db.create_all()
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
