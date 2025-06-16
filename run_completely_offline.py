#!/usr/bin/env python3
"""
Completely Offline Fee Management System
पूर्णपणे ऑफलाइन फी व्यवस्थापन सिस्टम

This system works without any internet connection.
हे सिस्टम internet connection शिवाय चालते.
"""

import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy.orm import DeclarativeBase
from werkzeug.utils import secure_filename
from datetime import datetime
import json

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create Flask application
app = Flask(__name__)

# Completely offline configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
instance_dir = os.path.join(BASE_DIR, 'instance')
os.makedirs(instance_dir, exist_ok=True)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(instance_dir, "school_fees.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = "offline_fee_management_sanskruti_2025"

# School configuration
app.config['SCHOOL_NAME'] = "संस्कृती संवर्धन मंडळ"
app.config['SCHOOL_ADDRESS'] = "महाराष्ट्र, भारत"
app.config['SCHOOL_CONTACT'] = "०१२३४५६७८९०"

# Initialize database
db.init_app(app)

# Import models after app creation
from models import User, Student, FeeType, FeePayment, Receipt, ClassMaster, DivisionMaster

# Login manager setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Simple login route for offline system
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == 'admin' and password == 'admin123':
            # Create session
            session['user'] = 'admin'
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def index():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('index.html')

# Create database tables
def create_tables():
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")
        print("डेटाबेस टेबल यशस्वीपणे तयार केले!")

if __name__ == '__main__':
    # Create tables first
    create_tables()
    
    print("="*50)
    print("Starting COMPLETELY OFFLINE Fee Management System")
    print("पूर्णपणे ऑफलाइन फी व्यवस्थापन सिस्टम सुरू करत आहे")
    print("="*50)
    print("System running on: http://192.168.31.191:5000")
    print("सिस्टम चालू आहे: http://192.168.31.191:5000")
    print("Login: admin / admin123")
    print("NO INTERNET CONNECTION REQUIRED!")
    print("इंटरनेट कनेक्शनची गरज नाही!")
    print("="*50)
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )