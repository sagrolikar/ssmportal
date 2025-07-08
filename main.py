#!/usr/bin/env python3
"""
Main entry point for Clean Organizational Website
Completely independent system with external links to fee and report systems
"""

from simple_organizational_app import app

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
