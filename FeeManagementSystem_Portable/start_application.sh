#!/bin/bash

echo "================================"
echo "  Fee Management System"
echo "  संस्कृती संवर्धन मंडळ"
echo "================================"
echo ""
echo "Starting application..."
echo "Application will open in your default browser"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed on this system"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

# Install required packages
echo "Installing required packages..."
pip3 install flask flask-sqlalchemy flask-login openpyxl pandas weasyprint twilio gunicorn werkzeug psycopg2-binary xlsxwriter email-validator pyjwt oauthlib flask-dance

# Create instance directory if it doesn't exist
mkdir -p instance

# Start the Flask application
echo ""
echo "Starting Flask server..."
python3 main.py &

# Wait for server to start
sleep 3

# Open application in default browser
echo "Opening application in browser..."
if command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:5000
elif command -v open &> /dev/null; then
    open http://localhost:5000
else
    echo "Please open http://localhost:5000 in your browser"
fi

echo ""
echo "Application is now running!"
echo "Access it at: http://localhost:5000"
echo ""
echo "Default Login Credentials:"
echo "Table1: username=table1, password=table123"
echo "Table2: username=table2, password=table123"
echo "Table3: username=table3, password=table123"
echo "Admin: username=admin, password=password123"
echo ""
echo "To stop the application, press Ctrl+C"
echo ""

# Keep the script running
wait