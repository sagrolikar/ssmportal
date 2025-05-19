import os
import pandas as pd
import io
import uuid
import json
import openpyxl
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
from datetime import datetime
import weasyprint
from flask import make_response

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create Flask application
app = Flask(__name__)

# Load configuration
app.config.from_object('config.Config')
app.secret_key = os.environ.get("SESSION_SECRET", "dev_key_for_fee_management")

# Configure the application
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
db.init_app(app)

# Import models
from models import Student, FeeType, FeePayment, Receipt

# Routes
# Helper functions for dashboard stats
def get_total_collected():
    """Get total fees collected"""
    try:
        total = db.session.query(db.func.sum(Receipt.total_amount)).scalar() or 0
        return float(total)
    except:
        return 0

def get_total_payments():
    """Get total number of fee payments"""
    try:
        return Receipt.query.count()
    except:
        return 0

def get_total_students():
    """Get total number of students"""
    try:
        return Student.query.count()
    except:
        return 0

def calculate_target_percent():
    """Calculate percentage of target achieved"""
    try:
        # This is a placeholder - in a real app, you would calculate against a defined target
        total_collected = get_total_collected()
        # Example: Assuming target is ₹10,00,000
        target = 1000000
        percent = (total_collected / target) * 100
        return min(round(percent, 1), 100)
    except:
        return 0

def get_monthly_collections():
    """Get collections by month for the current year"""
    try:
        from sqlalchemy import extract
        # Get current year
        current_year = datetime.now().year
        
        # Initialize data for all months
        monthly_data = [0] * 12
        
        # Get the collections data
        collections = db.session.query(
            extract('month', Receipt.payment_date).label('month'),
            db.func.sum(Receipt.total_amount).label('amount')
        ).filter(
            extract('year', Receipt.payment_date) == current_year
        ).group_by(
            extract('month', Receipt.payment_date)
        ).all()
        
        # Fill the data
        for month, amount in collections:
            monthly_data[int(month) - 1] = float(amount)
        
        return monthly_data
    except:
        return [0] * 12

def get_fee_type_distribution():
    """Get fee distribution by category"""
    try:
        # Get total amount by fee type
        regular_fees = db.session.query(db.func.sum(FeePayment.amount)).join(FeeType).filter(
            FeeType.category == "नियमित फी"
        ).scalar() or 0
        
        package_fees = db.session.query(db.func.sum(FeePayment.amount)).join(FeeType).filter(
            FeeType.category == "पॅकेज फी"
        ).scalar() or 0
        
        other_fees = db.session.query(db.func.sum(FeePayment.amount)).join(FeeType).filter(
            FeeType.category != "नियमित फी",
            FeeType.category != "पॅकेज फी"
        ).scalar() or 0
        
        return {
            'labels': ['नियमित फी', 'पॅकेज फी', 'इतर'],
            'data': [float(regular_fees), float(package_fees), float(other_fees)]
        }
    except:
        return {
            'labels': ['नियमित फी', 'पॅकेज फी', 'इतर'],
            'data': [0, 0, 0]
        }

@app.route('/')
def index():
    # Get school information from database or config
    school_info = {
        'name': app.config.get('SCHOOL_NAME', 'संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल जुनियर कॉलेज'),
        'logo': app.config.get('SCHOOL_LOGO', None),
        'address': app.config.get('SCHOOL_ADDRESS', ''),
        'contact': app.config.get('SCHOOL_CONTACT', ''),
        'established': app.config.get('SCHOOL_ESTABLISHED', '')
    }
    
    # Get dashboard stats
    stats = {
        'total_collected': get_total_collected(),
        'total_payments': get_total_payments(),
        'total_students': get_total_students(),
        'target_percent': calculate_target_percent()
    }
    
    return render_template('index.html', 
                          school_name=school_info['name'],
                          school_logo=school_info['logo'],
                          school_address=school_info['address'],
                          school_contact=school_info['contact'],
                          school_established=school_info['established'],
                          stats=stats)

# Dashboard API
@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    # Get collection by month
    monthly_collections = get_monthly_collections()
    
    # Get fee type distribution
    fee_distribution = get_fee_type_distribution()
    
    return jsonify({
        'total_collected': get_total_collected(),
        'total_payments': get_total_payments(),
        'total_students': get_total_students(),
        'target_percent': calculate_target_percent(),
        'monthly_collections': monthly_collections,
        'fee_type_distribution': fee_distribution
    })

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    # Check if user is logged in as admin
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
        
    fee_types = FeeType.query.all()
    
    # Get school information from config
    school_info = {
        'name': app.config.get('SCHOOL_NAME', 'संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल जुनियर कॉलेज'),
        'logo': app.config.get('SCHOOL_LOGO', None),
        'address': app.config.get('SCHOOL_ADDRESS', ''),
        'contact': app.config.get('SCHOOL_CONTACT', ''),
        'established': app.config.get('SCHOOL_ESTABLISHED', '')
    }
    
    return render_template('settings.html', 
                        fee_types=fee_types,
                        school_name=school_info['name'],
                        school_logo=school_info['logo'],
                        school_address=school_info['address'],
                        school_contact=school_info['contact'],
                        school_established=school_info['established'])

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # Default admin credentials (in real app, this should be in database/config)
    ADMIN_USERNAME = 'admin'
    ADMIN_PASSWORD = 'password123'
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('settings'))
        else:
            flash('अवैध युजरनेम किंवा पासवर्ड.', 'danger')
    
    return render_template('admin_login.html')

@app.route('/api/fee_types', methods=['GET'])
def get_fee_types():
    category = request.args.get('category')
    query = FeeType.query
    
    if category:
        query = query.filter_by(category=category)
        
    fee_types = query.all()
    return jsonify([{
        'id': fee.id,
        'name': fee.name,
        'amount': fee.amount,
        'category': fee.category
    } for fee in fee_types])

@app.route('/api/fee_types/update', methods=['POST'])
def update_fee_types():
    data = request.json
    
    for fee_data in data:
        fee_type = FeeType.query.get(fee_data['id'])
        if fee_type:
            fee_type.amount = fee_data['amount']
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/fee_types/add', methods=['POST'])
def add_fee_type():
    data = request.json
    
    new_fee = FeeType(
        name=data['name'],
        amount=data['amount'],
        category=data['category']
    )
    
    db.session.add(new_fee)
    db.session.commit()
    
    return jsonify({
        'id': new_fee.id,
        'name': new_fee.name,
        'amount': new_fee.amount,
        'category': new_fee.category
    })
    
@app.route('/api/fee_types/delete/<int:fee_id>', methods=['DELETE'])
def delete_fee_type(fee_id):
    fee_type = FeeType.query.get_or_404(fee_id)
    
    try:
        db.session.delete(fee_type)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/fee_collection')
def fee_collection():
    students = Student.query.all()
    fee_types = FeeType.query.all()
    return render_template('fee_collection.html', students=students, fee_types=fee_types, school_name=app.config['SCHOOL_NAME'])

@app.route('/api/students', methods=['GET'])
def get_students():
    students = Student.query.all()
    return jsonify([{
        'id': student.id,
        'name': student.name,
        'roll_number': student.roll_number,
        'standard': student.standard,
        'division': student.division,
        'admission_number': student.admission_number
    } for student in students])

@app.route('/api/students/search', methods=['GET'])
def search_students():
    query = request.args.get('query', '')
    students = Student.query.filter(
        (Student.name.like(f'%{query}%')) |
        (Student.roll_number.like(f'%{query}%')) |
        (Student.admission_number.like(f'%{query}%'))
    ).all()
    
    return jsonify([{
        'id': student.id,
        'name': student.name,
        'roll_number': student.roll_number,
        'standard': student.standard,
        'division': student.division,
        'admission_number': student.admission_number
    } for student in students])

@app.route('/api/students/add', methods=['POST'])
def add_student():
    data = request.json
    
    new_student = Student(
        name=data['name'],
        roll_number=data['roll_number'],
        standard=data['standard'],
        division=data['division'],
        admission_number=data['admission_number']
    )
    
    db.session.add(new_student)
    db.session.commit()
    
    return jsonify({
        'id': new_student.id,
        'name': new_student.name,
        'roll_number': new_student.roll_number,
        'standard': new_student.standard,
        'division': new_student.division,
        'admission_number': new_student.admission_number
    })
    
@app.route('/api/students/delete/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Delete a student and all their associated records"""
    try:
        # Find the student
        student = Student.query.get(student_id)
        if not student:
            return jsonify({'success': False, 'error': 'विद्यार्थी आढळला नाही'}), 404
        
        # Get student name for response
        student_name = student.name
        
        # Delete all receipts and fee payments for this student
        for receipt in student.receipts:
            # First delete all fee payments associated with this receipt
            FeePayment.query.filter_by(receipt_id=receipt.id).delete()
            
        # Now delete all receipts
        Receipt.query.filter_by(student_id=student.id).delete()
        
        # Finally delete the student
        db.session.delete(student)
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': f'विद्यार्थी "{student_name}" यशस्वीरित्या हटवला गेला'
        })
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting student: {e}")
        return jsonify({'success': False, 'error': 'विद्यार्थी हटवताना त्रुटी आली'}), 500
        
@app.route('/api/students/delete-all', methods=['DELETE'])
def delete_all_students():
    """Delete all students and their associated records"""
    try:
        # Count total students for response
        total_students = Student.query.count()
        
        if total_students == 0:
            return jsonify({'success': False, 'error': 'कोणतेही विद्यार्थी नाही'}), 404
        
        # First delete all fee payments
        FeePayment.query.delete()
        
        # Then delete all receipts
        Receipt.query.delete()
        
        # Finally delete all students
        Student.query.delete()
        
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': f'एकूण {total_students} विद्यार्थी यशस्वीरित्या हटवले गेले',
            'count': total_students
        })
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting all students: {e}")
        return jsonify({'success': False, 'error': 'विद्यार्थी हटवताना त्रुटी आली'}), 500

@app.route('/api/collect_fee', methods=['POST'])
def collect_fee():
    data = request.json
    student_id = data['student_id']
    fee_details = data['fee_details']
    payment_mode = data['payment_mode']
    payment_reference = data.get('payment_reference', '')
    total_amount = data['total_amount']
    fee_category = data.get('fee_category', "नियमित फी")  # Default to regular fee if not specified
    
    # Determine fee category based on fee types if not explicitly provided
    if 'fee_category' not in data:
        # Check if fee types include package fees
        for fee in fee_details:
            fee_type = FeeType.query.get(fee['fee_type_id'])
            if fee_type and fee_type.category == "पॅकेज फी":
                fee_category = "पॅकेज फी"
                break
    
    # Create a new receipt
    receipt = Receipt(
        student_id=student_id,
        payment_date=datetime.now(),
        total_amount=total_amount,
        payment_mode=payment_mode,
        payment_reference=payment_reference,
        fee_category=fee_category
    )
    
    db.session.add(receipt)
    db.session.flush()  # This assigns the ID to the receipt
    
    # Generate the unique receipt number
    receipt_number = receipt.generate_receipt_number()
    
    # Create fee payments
    for fee in fee_details:
        fee_payment = FeePayment(
            student_id=student_id,
            fee_type_id=fee['fee_type_id'],
            amount=fee['amount'],
            receipt_id=receipt.id,
            payment_date=datetime.now()
        )
        db.session.add(fee_payment)
    
    db.session.commit()
    
    return jsonify({
        'receipt_id': receipt.id,
        'receipt_number': receipt_number,
        'fee_category': fee_category,
        'success': True
    })

@app.route('/receipt/<int:receipt_id>')
def view_receipt(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    student = Student.query.get(receipt.student_id)
    fee_payments = FeePayment.query.filter_by(receipt_id=receipt_id).all()
    
    fee_details = []
    for payment in fee_payments:
        fee_type = FeeType.query.get(payment.fee_type_id)
        fee_details.append({
            'name': fee_type.name,
            'amount': payment.amount
        })
    
    # Check if PDF format is requested via query parameter
    if request.args.get('format') == 'dual':
        return render_template(
            'dual_receipt.html',
            receipt=receipt,
            student=student,
            fee_details=fee_details,
            school_name=app.config['SCHOOL_NAME']
        )
    
    return render_template(
        'receipt.html',
        receipt=receipt,
        student=student,
        fee_details=fee_details,
        school_name=app.config['SCHOOL_NAME']
    )

@app.route('/reports')
def reports():
    return render_template('reports.html', school_name=app.config['SCHOOL_NAME'])

@app.route('/api/reports/collections', methods=['GET'])
def get_collections_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    standard = request.args.get('standard')
    division = request.args.get('division')
    
    # Get all students matching the class filter if provided
    student_query = Student.query
    if standard:
        student_query = student_query.filter(Student.standard == standard)
    if division:
        student_query = student_query.filter(Student.division == division)
    
    students = student_query.all()
    student_ids = [student.id for student in students]
    
    # Filter receipts by date and student IDs
    query = Receipt.query
    
    if student_ids:
        query = query.filter(Receipt.student_id.in_(student_ids))
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d')
        query = query.filter(Receipt.payment_date >= start_date)
    
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(Receipt.payment_date <= end_date)
    
    receipts = query.all()
    
    report_data = []
    for receipt in receipts:
        student = Student.query.get(receipt.student_id)
        report_data.append({
            'receipt_id': receipt.id,
            'student_name': student.name,
            'standard': student.standard,
            'division': student.division,
            'payment_date': receipt.payment_date.strftime('%d-%m-%Y'),
            'total_amount': receipt.total_amount,
            'payment_mode': receipt.payment_mode
        })
    
    return jsonify(report_data)

@app.route('/api/reports/fee_types', methods=['GET'])
def get_fee_types_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    fee_types = FeeType.query.all()
    fee_type_totals = {}
    
    for fee_type in fee_types:
        fee_type_totals[fee_type.id] = {
            'name': fee_type.name,
            'total': 0
        }
    
    query = FeePayment.query
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d')
        query = query.filter(FeePayment.payment_date >= start_date)
    
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(FeePayment.payment_date <= end_date)
    
    payments = query.all()
    
    for payment in payments:
        if payment.fee_type_id in fee_type_totals:
            fee_type_totals[payment.fee_type_id]['total'] += payment.amount
    
    report_data = list(fee_type_totals.values())
    
    return jsonify(report_data)

# School settings update API
@app.route('/api/school/update', methods=['POST'])
def update_school_info():
    from config import save_school_settings, SCHOOL_SETTINGS
    
    # Copy current settings
    updated_settings = SCHOOL_SETTINGS.copy()
    
    # Update text fields
    if 'schoolName' in request.form:
        updated_settings['name'] = request.form['schoolName']
    if 'schoolAddress' in request.form:
        updated_settings['address'] = request.form['schoolAddress']
    if 'schoolContact' in request.form:
        updated_settings['contact'] = request.form['schoolContact']
    if 'schoolEstablished' in request.form:
        updated_settings['established'] = request.form['schoolEstablished']
    
    # Process logo upload if present
    if 'schoolLogo' in request.files:
        logo_file = request.files['schoolLogo']
        if logo_file and logo_file.filename:
            # Generate unique filename
            file_ext = os.path.splitext(logo_file.filename)[1].lower()
            if file_ext in ['.jpg', '.jpeg', '.png', '.gif']:
                safe_filename = f"school_logo_{uuid.uuid4().hex}{file_ext}"
                logo_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
                
                # Save the file
                logo_file.save(logo_path)
                
                # Update logo path in settings
                updated_settings['logo'] = safe_filename
    
    # Save updated settings
    save_school_settings(updated_settings)
    
    # Update app config with new settings
    app.config['SCHOOL_NAME'] = updated_settings['name']
    app.config['SCHOOL_LOGO'] = updated_settings['logo']
    app.config['SCHOOL_ADDRESS'] = updated_settings['address']
    app.config['SCHOOL_CONTACT'] = updated_settings['contact']
    app.config['SCHOOL_ESTABLISHED'] = updated_settings['established']
    
    return jsonify({'success': True, 'message': 'शाळेची माहिती यशस्वीरित्या अपडेट केली आहे.'})

# PDF report generation
@app.route('/api/reports/pdf', methods=['GET'])
def generate_pdf_report():
    report_type = request.args.get('type', 'collections')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    standard = request.args.get('standard')
    division = request.args.get('division')
    
    # Build query parameters
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    if standard:
        params['standard'] = standard
    if division:
        params['division'] = division
    
    # Set report title and headers based on type
    if report_type == 'collections':
        report_data = get_collections_report_data(params)
        report_title = 'फी जमा अहवाल'
        headers = ['पावती क्र.', 'विद्यार्थी नाव', 'इयत्ता', 'तुकडी', 'दिनांक', 'रक्कम (₹)', 'पेमेंट पद्धत']
        filename = 'fee_collections_report.pdf'
        
        # Extract total amount
        total = sum([item['रक्कम (₹)'] for item in report_data])
        
        # Format data for template
        table_data = [[
            item['पावती क्र.'],
            item['विद्यार्थी नाव'],
            item['इयत्ता'],
            item['तुकडी'],
            item['दिनांक'],
            item['रक्कम (₹)'],
            item['पेमेंट पद्धत']
        ] for item in report_data]
        
    elif report_type == 'fee_types':
        report_data = get_fee_types_report_data(params)
        report_title = 'फी प्रकार अहवाल'
        headers = ['फी प्रकार', 'श्रेणी', 'एकूण रक्कम (₹)', 'पावत्यांची संख्या']
        filename = 'fee_types_report.pdf'
        
        # Extract total amount
        total = sum([item['एकूण रक्कम (₹)'] for item in report_data])
        
        # Format data for template
        table_data = [[
            item['फी प्रकार'],
            item['श्रेणी'],
            item['एकूण रक्कम (₹)'],
            item['पावत्यांची संख्या']
        ] for item in report_data]
        
    elif report_type == 'regular-fee':
        # Filter fee types by category
        report_data = get_fee_types_report_data(params)
        report_data = [item for item in report_data if item['श्रेणी'] == 'नियमित फी']
        report_title = 'नियमित फी अहवाल'
        headers = ['फी प्रकार', 'एकूण रक्कम (₹)', 'पावत्यांची संख्या']
        filename = 'regular_fee_report.pdf'
        
        # Extract total amount
        total = sum([item['एकूण रक्कम (₹)'] for item in report_data])
        
        # Format data for template
        table_data = [[
            item['फी प्रकार'],
            item['एकूण रक्कम (₹)'],
            item['पावत्यांची संख्या']
        ] for item in report_data]
        
    elif report_type == 'package-fee':
        # Filter fee types by category
        report_data = get_fee_types_report_data(params)
        report_data = [item for item in report_data if item['श्रेणी'] == 'पॅकेज फी']
        report_title = 'पॅकेज फी अहवाल'
        headers = ['फी प्रकार', 'एकूण रक्कम (₹)', 'पावत्यांची संख्या']
        filename = 'package_fee_report.pdf'
        
        # Extract total amount
        total = sum([item['एकूण रक्कम (₹)'] for item in report_data])
        
        # Format data for template
        table_data = [[
            item['फी प्रकार'],
            item['एकूण रक्कम (₹)'],
            item['पावत्यांची संख्या']
        ] for item in report_data]
        
    elif report_type == 'class':
        report_data = get_class_report_data(params)
        # Define class_info here
        class_info_text = f"इयत्ता: {standard}" + (f", तुकडी: {division}" if division else "")
        report_title = f'वर्ग निहाय अहवाल - {class_info_text}'
        headers = ['पावती क्र.', 'विद्यार्थी नाव', 'रोल नंबर', 'प्रवेश क्रमांक', 'दिनांक', 'रक्कम (₹)', 'पेमेंट पद्धत']
        filename = f'class_{standard}_{division}_report.pdf'
        
        # Extract total amount
        total = sum([item['रक्कम (₹)'] for item in report_data])
        
        # Format data for template
        table_data = [[
            item['पावती क्र.'],
            item['विद्यार्थी नाव'],
            item['रोल नंबर'],
            item['प्रवेश क्रमांक'],
            item['दिनांक'],
            item['रक्कम (₹)'],
            item['पेमेंट पद्धत']
        ] for item in report_data]
    else:
        return jsonify({'success': False, 'error': 'अवैध अहवाल प्रकार'}), 400
    
    # Date range for report
    date_range = ""
    if start_date and end_date:
        start = datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        end = datetime.strptime(end_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        date_range = f"{start} ते {end}"
    elif start_date:
        start = datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        date_range = f"{start} पासून"
    elif end_date:
        end = datetime.strptime(end_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        date_range = f"{end} पर्यंत"
    
    # Today's date
    today_date = datetime.now().strftime('%d-%m-%Y')
    
    # Get school information
    school_name = app.config.get('SCHOOL_NAME', 'संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल जुनियर कॉलेज')
    school_address = app.config.get('SCHOOL_ADDRESS', '')
    
    # School logo path - if present
    school_logo = None
    logo_filename = app.config.get('SCHOOL_LOGO')
    if logo_filename:
        school_logo = os.path.join(app.config['UPLOAD_FOLDER'], logo_filename)
        if not os.path.exists(school_logo):
            school_logo = None
    
    # Render HTML template
    html = render_template(
        'report_pdf_template.html',
        title=report_title,
        report_title=report_title,
        headers=headers,
        data=table_data,
        total=total,
        today_date=today_date,
        date_range=date_range,
        class_info=class_info_text if report_type == 'class' else None,
        school_name=school_name,
        school_address=school_address,
        school_logo=school_logo
    )
    
    # Generate PDF
    pdf = weasyprint.HTML(string=html).write_pdf()
    
    # Create response
    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    
    return response

# Excel report generation
@app.route('/api/reports/export', methods=['GET'])
def export_report_excel():
    report_type = request.args.get('type', 'collections')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    standard = request.args.get('standard')
    division = request.args.get('division')
    
    # Build query parameters
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    if standard:
        params['standard'] = standard
    if division:
        params['division'] = division
    
    # Get report data based on type
    if report_type == 'collections':
        report_data = get_collections_report_data(params)
        filename = 'fee_collections_report.xlsx'
        sheet_name = 'फी जमा अहवाल'
    elif report_type == 'fee_types':
        report_data = get_fee_types_report_data(params)
        filename = 'fee_types_report.xlsx'
        sheet_name = 'फी प्रकार अहवाल'
    elif report_type == 'regular-fee':
        # Get detailed payment data for regular fees
        report_data = get_fee_category_report_data(params, 'नियमित फी')
        filename = 'regular_fee_report.xlsx'
        sheet_name = 'नियमित फी अहवाल'
    elif report_type == 'package-fee':
        # Get detailed payment data for package fees
        report_data = get_fee_category_report_data(params, 'पॅकेज फी')
        filename = 'package_fee_report.xlsx'
        sheet_name = 'पॅकेज फी अहवाल'
    elif report_type == 'class':
        report_data = get_class_report_data(params)
        filename = f'class_{standard}_{division}_report.xlsx'
        sheet_name = 'वर्ग निहाय अहवाल'
    else:
        return jsonify({'success': False, 'error': 'अवैध अहवाल प्रकार'}), 400
    
    # Get current date for report title
    today_date = datetime.now().strftime('%d/%m/%Y')
    
    # Create Excel workbook directly with openpyxl for better control over formatting
    output = io.BytesIO()
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    
    # Special formatting for regular-fee and package-fee reports to match upload templates
    if report_type in ['regular-fee', 'package-fee']:
        # Convert report data to proper format to match upload template
        if report_data:
            # Row 1: Title centered across all columns with date
            title_text = 'नियमित फी दैनिक अहवाल' if report_type == 'regular-fee' else 'पॅकेज फी'
            
            # Determine columns based on report type
            if report_type == 'regular-fee':
                columns = [
                    'अ.क्र.', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
                    'शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प', 'विद्याव्रत', 
                    'इमारत देखभाल व स्वच्छता शुल्क', 'संगणक पाचवी ते आठवी', 
                    'सेमी इंग्रजी माध्यम पाचवी ते आठवी', 'सेमी इंग्रजी माध्यम नववी ते दहावी',
                    'सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी', 'सरदार वस्तीगृह',
                    'शैक्षणिक साहित्य शुल्क', 'अनुसया मुलींचे वस्तीगृह', 'एकूण'
                ]
            else:  # package-fee
                columns = [
                    'अ.क्र.', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
                    'स्पोकन इंग्लिश', 'संगणक कोर्सेस', 'अटल कोर्सेस', 
                    'तंत्र 6 वी 7 वी V1', 'तंत्र 8 वी ते 10 वी V1, V3', 
                    'चित्रकला शिल्प', 'संगीत गायन वादन नृत्य', 
                    'एकलव्य क्रीडा प्रबोधिनी, जलतरणी का अश्वारोहण', 'एकूण'
                ]
            
            # Title row
            worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
            title_cell = worksheet.cell(row=1, column=1)
            title_cell.value = f'{title_text} - {today_date}'
            title_cell.alignment = openpyxl.styles.Alignment(horizontal='center')
            title_cell.font = openpyxl.styles.Font(bold=True, size=12)
            
            # Add column headers in row 2
            for col_idx, header in enumerate(columns, start=1):
                cell = worksheet.cell(row=2, column=col_idx)
                cell.value = header
                cell.alignment = openpyxl.styles.Alignment(horizontal='center', vertical='center', wrap_text=True)
                cell.border = openpyxl.styles.Border(
                    left=openpyxl.styles.Side(style='thin'),
                    right=openpyxl.styles.Side(style='thin'),
                    top=openpyxl.styles.Side(style='thin'),
                    bottom=openpyxl.styles.Side(style='thin')
                )
                
                # Yellow highlight for the date column
                if header == 'दिनांक':
                    cell.fill = openpyxl.styles.PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            
            # Add data rows starting at row 3
            for row_idx, row_data in enumerate(report_data, start=3):
                # Map data from original format to the template format
                # First, extract values we have from the report data
                receipt_no = row_data.get('पावती क्र.', '')
                student_name = row_data.get('विद्यार्थी नाव', '')
                std = row_data.get('इयत्ता', '')
                date = row_data.get('दिनांक', '')
                amount = row_data.get('रक्कम (₹)', '')
                payment_method = row_data.get('पेमेंट पद्धत', '')
                fee_name = row_data.get('फी प्रकार', '')
                
                # Now map to our template columns
                row_values = [''] * len(columns)  # Initialize with empty strings
                row_values[0] = str(row_idx - 2)  # Serial number (अ.क्र.)
                row_values[1] = receipt_no
                row_values[2] = student_name
                row_values[3] = std
                row_values[4] = date
                
                # Fee amount goes into the specific fee type column
                if report_type == 'regular-fee':
                    # Map fee name to column index - this needs customization based on actual fee names
                    fee_column_index = 5  # Default to first fee column
                    if fee_name in ['शैक्षणिक शुल्क', 'गुणवत्ता विकास प्रकल्प']:
                        fee_column_index = 5
                    elif fee_name == 'विद्याव्रत':
                        fee_column_index = 6
                    elif fee_name in ['इमारत देखभाल', 'स्वच्छता शुल्क']:
                        fee_column_index = 7
                    elif fee_name == 'संगणक पाचवी ते आठवी':
                        fee_column_index = 8
                    # ... and so on for other fee types
                    
                    row_values[fee_column_index] = amount
                    row_values[-1] = f'₹{amount}'  # Total in last column
                else:
                    # Similar mapping for package fees
                    fee_column_index = 5  # Default
                    if fee_name == 'स्पोकन इंग्लिश':
                        fee_column_index = 5
                    elif fee_name == 'संगणक कोर्सेस':
                        fee_column_index = 6
                    # ... and so on
                    
                    row_values[fee_column_index] = amount
                    row_values[-1] = f'₹{amount}'  # Total in last column
                
                # Write the row to the worksheet
                for col_idx, value in enumerate(row_values, start=1):
                    cell = worksheet.cell(row=row_idx, column=col_idx)
                    cell.value = value
                    cell.border = openpyxl.styles.Border(
                        left=openpyxl.styles.Side(style='thin'),
                        right=openpyxl.styles.Side(style='thin'),
                        top=openpyxl.styles.Side(style='thin'),
                        bottom=openpyxl.styles.Side(style='thin')
                    )
                    
                    # Yellow highlight for date cells
                    if col_idx == 5:  # दिनांक column
                        cell.fill = openpyxl.styles.PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            
            # Add total row
            total_row = len(report_data) + 3
            
            # Set total label
            if report_type == 'regular-fee':
                worksheet.cell(row=total_row, column=15).value = 'एकूण रक्कम:'
            else:  # package-fee
                worksheet.cell(row=total_row, column=13).value = 'एकूण रक्कम:'
            
            # Calculate total amount
            total_amount = sum(float(row_data.get('रक्कम (₹)', '0').replace('₹', '').replace(',', '')) 
                              for row_data in report_data)
            
            # Set total amount cell
            total_amount_cell = worksheet.cell(row=total_row, column=16 if report_type == 'regular-fee' else 14)
            total_amount_cell.value = f'₹{total_amount:,.2f}'
            total_amount_cell.alignment = openpyxl.styles.Alignment(horizontal='right')
            
            # Set column widths optimized for A4 landscape format
            column_widths = {}
            if report_type == 'regular-fee':
                # A4 landscape dimensions are 297mm x 210mm
                # Adjust column widths to fit on a single page
                column_widths = {
                    'A': 4,   # अ.क्र.
                    'B': 8,   # पावती क्र.
                    'C': 15,  # विद्यार्थाचे नाव
                    'D': 4,   # वर्ग
                    'E': 8,   # दिनांक
                    'F': 12,  # शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प
                    'G': 10,  # विद्याव्रत
                    'H': 12,  # इमारत देखभाल व स्वच्छता शुल्क
                    'I': 10,  # संगणक पाचवी ते आठवी
                    'J': 12,  # सेमी इंग्रजी माध्यम पाचवी ते आठवी
                    'K': 12,  # सेमी इंग्रजी माध्यम नववी ते दहावी
                    'L': 12,  # सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी
                    'M': 10,  # सरदार वस्तीगृह
                    'N': 10,  # शैक्षणिक साहित्य शुल्क
                    'O': 12,  # अनुसया मुलींचे वस्तीगृह
                    'P': 6,   # एकूण
                }
            else:  # package-fee
                column_widths = {
                    'A': 4,   # अ.क्र.
                    'B': 8,   # पावती क्र.
                    'C': 15,  # विद्यार्थाचे नाव
                    'D': 4,   # वर्ग
                    'E': 8,   # दिनांक
                    'F': 10,  # स्पोकन इंग्लिश
                    'G': 10,  # संगणक कोर्सेस
                    'H': 10,  # अटल कोर्सेस
                    'I': 10,  # तंत्र 6 वी 7 वी V1
                    'J': 15,  # तंत्र 8 वी ते 10 वी V1, V3
                    'K': 10,  # चित्रकला शिल्प
                    'L': 12,  # संगीत गायन वादन नृत्य
                    'M': 18,  # एकलव्य क्रीडा प्रबोधिनी, जलतरणी का अश्वारोहण
                    'N': 6,   # एकूण
                }
            
            for col_letter, width in column_widths.items():
                worksheet.column_dimensions[col_letter].width = width
                
            # Set up page for A4 landscape format
            worksheet.page_setup.orientation = openpyxl.worksheet.worksheet.Worksheet.ORIENTATION_LANDSCAPE
            worksheet.page_setup.paperSize = openpyxl.worksheet.worksheet.Worksheet.PAPERSIZE_A4
            worksheet.page_setup.fitToPage = True
            worksheet.page_setup.fitToHeight = 1
            worksheet.page_setup.fitToWidth = 1
            
            # Adjust row heights
            worksheet.row_dimensions[2].height = 40  # Make header row taller for wrapping text
    else:
        # For other report types, use pandas DataFrame
        df = pd.DataFrame(report_data)
        
        # Write data to worksheet
        if not df.empty:
            # Add headers
            for col_idx, header in enumerate(df.columns, start=1):
                cell = worksheet.cell(row=1, column=col_idx)
                cell.value = header
                cell.font = openpyxl.styles.Font(bold=True)
                cell.alignment = openpyxl.styles.Alignment(horizontal='center')
                cell.border = openpyxl.styles.Border(
                    left=openpyxl.styles.Side(style='thin'),
                    right=openpyxl.styles.Side(style='thin'),
                    top=openpyxl.styles.Side(style='thin'),
                    bottom=openpyxl.styles.Side(style='thin')
                )
            
            # Add data rows
            for row_idx, row in enumerate(df.itertuples(index=False), start=2):
                for col_idx, value in enumerate(row, start=1):
                    cell = worksheet.cell(row=row_idx, column=col_idx)
                    cell.value = value
                    cell.border = openpyxl.styles.Border(
                        left=openpyxl.styles.Side(style='thin'),
                        right=openpyxl.styles.Side(style='thin'),
                        top=openpyxl.styles.Side(style='thin'),
                        bottom=openpyxl.styles.Side(style='thin')
                    )
            
            # Set column widths
            for col_idx, col in enumerate(df.columns, start=1):
                col_letter = openpyxl.utils.get_column_letter(col_idx)
                max_length = df[col].astype(str).map(len).max()
                adjusted_width = max(max_length + 2, len(str(col)) + 2)
                worksheet.column_dimensions[col_letter].width = adjusted_width
    
    # Save workbook
    workbook.save(output)
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

# Helper functions for reports
def get_fee_category_report_data(params, category):
    """Get detailed data for specific fee category (Regular or Package)"""
    # Get all fee payments for the specified category
    query = db.session.query(
        Receipt.id,
        Receipt.receipt_number,
        Receipt.payment_date,
        Receipt.payment_mode,
        Student.name,
        Student.standard,
        Student.division,
        FeeType.name.label('fee_name'),
        FeePayment.amount
    ).join(
        Student, Receipt.student_id == Student.id
    ).join(
        FeePayment, Receipt.id == FeePayment.receipt_id
    ).join(
        FeeType, FeePayment.fee_type_id == FeeType.id
    ).filter(
        Receipt.fee_category == category
    )
    
    # Apply date filters
    if 'start_date' in params:
        start_date = datetime.strptime(params['start_date'], '%Y-%m-%d')
        query = query.filter(Receipt.payment_date >= start_date)
    
    if 'end_date' in params:
        end_date = datetime.strptime(params['end_date'], '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(Receipt.payment_date <= end_date)
    
    # Filter by class if provided
    if 'standard' in params:
        query = query.filter(Student.standard == params['standard'])
    
    if 'division' in params:
        query = query.filter(Student.division == params['division'])
    
    # Order by payment date and receipt number
    query = query.order_by(Receipt.payment_date.desc(), Receipt.receipt_number)
    
    # Execute the query
    payments = query.all()
    
    # Convert to dictionary format for Excel
    result = []
    for p in payments:
        result.append({
            'पावती क्र.': p.receipt_number,
            'विद्यार्थी नाव': p.name,
            'इयत्ता': p.standard,
            'तुकडी': p.division,
            'दिनांक': p.payment_date.strftime('%d-%m-%Y'),
            'फी प्रकार': p.fee_name,
            'रक्कम (₹)': p.amount,
            'पेमेंट पद्धत': p.payment_mode
        })
    
    return result

def get_collections_report_data(params):
    query = Receipt.query
    
    if 'start_date' in params:
        start_date = datetime.strptime(params['start_date'], '%Y-%m-%d')
        query = query.filter(Receipt.payment_date >= start_date)
    
    if 'end_date' in params:
        end_date = datetime.strptime(params['end_date'], '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(Receipt.payment_date <= end_date)
    
    # Filter by class if provided
    if 'standard' in params or 'division' in params:
        # Get students matching the criteria
        student_query = Student.query
        if 'standard' in params:
            student_query = student_query.filter(Student.standard == params['standard'])
        if 'division' in params:
            student_query = student_query.filter(Student.division == params['division'])
        
        student_ids = [s.id for s in student_query.all()]
        if student_ids:
            query = query.filter(Receipt.student_id.in_(student_ids))
    
    receipts = query.all()
    
    # Prepare data for Excel
    report_data = []
    for receipt in receipts:
        student = Student.query.get(receipt.student_id)
        report_data.append({
            'पावती क्र.': receipt.id,
            'विद्यार्थी नाव': student.name,
            'इयत्ता': student.standard,
            'तुकडी': student.division,
            'रोल नंबर': student.roll_number,
            'प्रवेश क्रमांक': student.admission_number,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'रक्कम (₹)': receipt.total_amount,
            'पेमेंट पद्धत': receipt.payment_mode,
            'संदर्भ क्रमांक': receipt.payment_reference or ''
        })
    
    return report_data

def get_fee_types_report_data(params):
    # Get all fee payments within the date range
    query = FeePayment.query.join(Receipt)
    
    if 'start_date' in params:
        start_date = datetime.strptime(params['start_date'], '%Y-%m-%d')
        query = query.filter(Receipt.payment_date >= start_date)
    
    if 'end_date' in params:
        end_date = datetime.strptime(params['end_date'], '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(Receipt.payment_date <= end_date)
    
    payments = query.all()
    
    # Aggregate by fee type
    fee_type_totals = {}
    for payment in payments:
        fee_type = FeeType.query.get(payment.fee_type_id)
        if fee_type.id not in fee_type_totals:
            fee_type_totals[fee_type.id] = {
                'फी प्रकार': fee_type.name,
                'श्रेणी': fee_type.category,
                'एकूण रक्कम (₹)': 0,
                'पावत्यांची संख्या': 0
            }
        
        fee_type_totals[fee_type.id]['एकूण रक्कम (₹)'] += payment.amount
        fee_type_totals[fee_type.id]['पावत्यांची संख्या'] += 1
    
    return list(fee_type_totals.values())

def get_class_report_data(params):
    # Build query for students
    student_query = Student.query
    
    if 'standard' in params:
        student_query = student_query.filter(Student.standard == params['standard'])
    if 'division' in params:
        student_query = student_query.filter(Student.division == params['division'])
    
    students = student_query.all()
    student_ids = [s.id for s in students]
    
    # Get receipts for these students
    query = Receipt.query.filter(Receipt.student_id.in_(student_ids))
    
    if 'start_date' in params:
        start_date = datetime.strptime(params['start_date'], '%Y-%m-%d')
        query = query.filter(Receipt.payment_date >= start_date)
    
    if 'end_date' in params:
        end_date = datetime.strptime(params['end_date'], '%Y-%m-%d')
        end_date = datetime.combine(end_date, datetime.max.time())
        query = query.filter(Receipt.payment_date <= end_date)
    
    receipts = query.all()
    
    # Prepare data for Excel
    report_data = []
    for receipt in receipts:
        student = Student.query.get(receipt.student_id)
        report_data.append({
            'पावती क्र.': receipt.id,
            'विद्यार्थी नाव': student.name,
            'इयत्ता': student.standard,
            'तुकडी': student.division,
            'रोल नंबर': student.roll_number,
            'प्रवेश क्रमांक': student.admission_number,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'रक्कम (₹)': receipt.total_amount,
            'पेमेंट पद्धत': receipt.payment_mode
        })
    
    return report_data

# File upload routes
@app.route('/api/templates/download/regular_fee', methods=['GET'])
def download_regular_fee_template():
    # Create a template Excel file for regular fee upload exactly matching the original format
    output = io.BytesIO()
    
    # Create a workbook and select active worksheet
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = 'Sheet1'
    
    # Set the column headers exactly as in the original format
    headers = [
        'नियमित फी format', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
        'शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प', 'विद्याव्रत',
        'इमारत देखभाल व स्वच्छता शुल्क', 'संगणक पाचवी ते आठवी',
        'सेमी इंग्रजी माध्यम पाचवी ते आठवी', 'सेमी इंग्रजी माध्यम नववी ते दहावी',
        'सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी', 'सरदार वस्तीगृह',
        'शैक्षणिक साहित्य शुल्क', 'अनुसया मुलींचे वस्तीगृह', 'एकूण'
    ]
    
    # Add first row with header that says "अ.क्र." in first column
    worksheet.cell(row=1, column=1).value = "अ.क्र."
    # Add headers to first row
    for col, header in enumerate(headers[1:], start=2):
        worksheet.cell(row=1, column=col).value = header
        worksheet.cell(row=1, column=col).alignment = openpyxl.styles.Alignment(
            horizontal='center', vertical='center', wrap_text=True)
        worksheet.cell(row=1, column=col).border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
    
    # Add a sample row with data
    sample_data = ["1", "2EC73052", "विजय पाटील", "5 वी", "अ", "15-06-2024", 
                  "5000", "2000", "500", "3000", "", "", "", "", "550", "", "11050"]
    
    # Add sample data to second row
    for col, value in enumerate(sample_data, start=1):
        worksheet.cell(row=2, column=col).value = value
        worksheet.cell(row=2, column=col).alignment = openpyxl.styles.Alignment(
            horizontal='center', vertical='center')
        worksheet.cell(row=2, column=col).border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
        # Yellow highlight for the date column (column 5)
        if col == 5:  # दिनांक column
            worksheet.cell(row=2, column=col).fill = openpyxl.styles.PatternFill(
                start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
    
    # Set column widths
    column_widths = {
        'A': 8,   # अ.क्र.
        'B': 15,  # पावती क्र.
        'C': 25,  # विद्यार्थाचे नाव
        'D': 10,  # वर्ग
        'E': 15,  # दिनांक
        'F': 30,  # शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प
        'G': 15,  # विद्याव्रत
        'H': 30,  # इमारत देखभाल व स्वच्छता शुल्क
        'I': 25,  # संगणक पाचवी ते आठवी
        'J': 30,  # सेमी इंग्रजी माध्यम पाचवी ते आठवी
        'K': 30,  # सेमी इंग्रजी माध्यम नववी ते दहावी
        'L': 30,  # सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी
        'M': 20,  # सरदार वस्तीगृह
        'N': 25,  # शैक्षणिक साहित्य शुल्क
        'O': 25,  # अनुसया मुलींचे वस्तीगृह
        'P': 10,  # एकूण
    }
    
    for col_letter, width in column_widths.items():
        worksheet.column_dimensions[col_letter].width = width
    
    # Set page setup for printing
    worksheet.page_setup.orientation = worksheet.ORIENTATION_LANDSCAPE
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A4
    worksheet.page_setup.fitToPage = True
    worksheet.page_setup.fitToHeight = 0
    worksheet.page_setup.fitToWidth = 1
    
    # Adjust row heights
    worksheet.row_dimensions[1].height = 30  # Make header row taller for wrapping text
    
    for row_idx, row_data in enumerate(sample_data, start=3):
        for col_idx, value in enumerate(row_data, start=1):
            cell = worksheet.cell(row=row_idx, column=col_idx)
            cell.value = value
            cell.border = openpyxl.styles.Border(
                left=openpyxl.styles.Side(style='thin'),
                right=openpyxl.styles.Side(style='thin'),
                top=openpyxl.styles.Side(style='thin'),
                bottom=openpyxl.styles.Side(style='thin')
            )
    
    # Add instructions row
    instruction_row = 5
    cell = worksheet.cell(row=instruction_row, column=1)
    cell.value = 'सूचना: या Excel फाईल मध्ये विद्यार्थ्यांची माहिती भरून अपलोड करा. सर्व रकाने भरणे आवश्यक आहे.'
    worksheet.merge_cells(start_row=instruction_row, start_column=1, end_row=instruction_row, end_column=5)
    cell.font = openpyxl.styles.Font(italic=True, color="FF0000")
    
    # Apply borders to all cells
    for row in range(1, 5):
        for col in range(1, 6):
            if not (row == 1 and col > 1):  # Skip first row merged cells
                cell = worksheet.cell(row=row, column=col)
                if not hasattr(cell, 'border') or cell.border is None:
                    cell.border = openpyxl.styles.Border(
                        left=openpyxl.styles.Side(style='thin'),
                        right=openpyxl.styles.Side(style='thin'),
                        top=openpyxl.styles.Side(style='thin'),
                        bottom=openpyxl.styles.Side(style='thin')
                    )
    
    # Set column widths
    column_widths = {
        'A': 30,  # विद्यार्थाचे नाव
        'B': 15,  # अनुक्रमांक
        'C': 15,  # इयत्ता
        'D': 10,  # तुकडी
        'E': 20,  # प्रवेश क्रमांक
    }
    
    for col_letter, width in column_widths.items():
        worksheet.column_dimensions[col_letter].width = width
    
    # Adjust row heights
    worksheet.row_dimensions[2].height = 40  # Make header row taller for wrapping text
    
    # Save the workbook
    workbook.save(output)
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name='niyamit_fee_template.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/api/templates/download/package_fee', methods=['GET'])
def download_package_fee_template():
    # Create a template Excel file for package fee upload exactly matching the original format
    output = io.BytesIO()
    
    # Create a workbook and select active worksheet
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = 'Sheet1'
    
    # Set the column headers exactly as in the original format
    headers = [
        'पॅकेज फी format', 'पावती क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक',
        'स्पोकन इंग्लिश', 'संगणक कोर्सेस', 'अटल कोर्सेस', 
        'तंत्र 6 वी 7 वी V1', 'तंत्र 8 वी ते 10 वी V1, V3', 
        'चित्रकला शिल्प', 'संगीत गायन वादन नृत्य', 
        'एकलव्य क्रीडा प्रबोधिनी', 'एकूण'
    ]
    
    # Add first row with header that says "अ.क्र." in first column
    worksheet.cell(row=1, column=1).value = "अ.क्र."
    # Add headers to first row
    for col, header in enumerate(headers[1:], start=2):
        worksheet.cell(row=1, column=col).value = header
        worksheet.cell(row=1, column=col).alignment = openpyxl.styles.Alignment(
            horizontal='center', vertical='center', wrap_text=True)
        worksheet.cell(row=1, column=col).border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
    
    # Sample data row
    sample_data = ['1', 'EPKG1234', 'विजय शर्मा', '6 वी', 'अ', '15-06-2024', 
                  '2000', '3000', '1500', '2500', '1000', '450', '', '', '10450']
    
    # Add sample data to second row
    for col, value in enumerate(sample_data, start=1):
        worksheet.cell(row=2, column=col).value = value
        worksheet.cell(row=2, column=col).alignment = openpyxl.styles.Alignment(
            horizontal='center', vertical='center')
        worksheet.cell(row=2, column=col).border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
        # Yellow highlight for the 'दिनांक' column (column 5)
        if col == 5:  # दिनांक column
            worksheet.cell(row=2, column=col).fill = openpyxl.styles.PatternFill(
                start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

    
    # Row 3: Sample data - exact match with image
    sample_data = [
        '1', 'EBFP2708', 'मनोज शीतलकुमार जोशी', '5', '27/02/2025', 
        '₹1,500', '₹2,100', '', '', '', '', '', '', '₹10,450'
    ]
    
    for col, value in enumerate(sample_data, start=1):
        cell = worksheet.cell(row=3, column=col)
        cell.value = value
        cell.border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
        # Yellow highlight for date cell
        if col == 5:  # दिनांक column (E column)
            cell.fill = openpyxl.styles.PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        # Make currency values right-aligned
        if col in [6, 7, 14] or (isinstance(value, str) and value.startswith('₹')):
            cell.alignment = openpyxl.styles.Alignment(horizontal='right')
    
    # Add total row (row 4) for the example
    worksheet.cell(row=4, column=13).value = 'एकूण रक्कम:'
    total_cell = worksheet.cell(row=4, column=14)
    total_cell.value = '₹10,450'
    total_cell.alignment = openpyxl.styles.Alignment(horizontal='right')
    
    # Apply borders to all cells including empty ones
    for row in range(1, 5):  # Including title, headers, data and total row
        for col in range(1, 15):
            if not (row == 1 and col > 1):  # Skip first row merged cells
                cell = worksheet.cell(row=row, column=col)
                if not hasattr(cell, 'border') or cell.border is None:
                    cell.border = openpyxl.styles.Border(
                        left=openpyxl.styles.Side(style='thin'),
                        right=openpyxl.styles.Side(style='thin'),
                        top=openpyxl.styles.Side(style='thin'),
                        bottom=openpyxl.styles.Side(style='thin')
                    )
    
    # Set column widths optimized for A4 landscape format
    column_widths = {
        'A': 4,   # अ.क्र.
        'B': 8,   # पावती क्र.
        'C': 15,  # विद्यार्थाचे नाव
        'D': 4,   # वर्ग
        'E': 8,   # दिनांक
        'F': 10,  # स्पोकन इंग्लिश
        'G': 10,  # संगणक कोर्सेस
        'H': 10,  # अटल कोर्सेस
        'I': 10,  # तंत्र 6 वी 7 वी V1
        'J': 12,  # तंत्र 8 वी ते 10 वी V1, V3
        'K': 10,  # चित्रकला शिल्प
        'L': 12,  # संगीत गायन वादन नृत्य
        'M': 18,  # एकलव्य क्रीडा प्रबोधिनी, जलतरणी का अश्वारोहण
        'N': 6,   # एकूण
    }
    
    for col_letter, width in column_widths.items():
        worksheet.column_dimensions[col_letter].width = width
    
    # Set up page for A4 landscape format
    worksheet.page_setup.orientation = openpyxl.worksheet.worksheet.Worksheet.ORIENTATION_LANDSCAPE
    worksheet.page_setup.paperSize = openpyxl.worksheet.worksheet.Worksheet.PAPERSIZE_A4
    worksheet.page_setup.fitToPage = True
    worksheet.page_setup.fitToHeight = 1
    worksheet.page_setup.fitToWidth = 1
    
    # Adjust row heights
    worksheet.row_dimensions[2].height = 40  # Make header row taller for wrapping text
    
    # Center-align the main header
    title_cell = worksheet.cell(row=1, column=1)
    title_cell.alignment = openpyxl.styles.Alignment(horizontal='center')
    
    # Save the workbook
    workbook.save(output)
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name='package_fee_template.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/api/upload/regular_fee', methods=['POST'])
def upload_regular_fee():
    print("Starting regular fee upload...")
    print("UPLOAD TYPE: REGULAR FEE (नियमित फी)")
    if 'file' not in request.files:
        print("Error: No file found in request.files")
        return jsonify({'success': False, 'error': 'कोणतीही फाईल आढळली नाही'}), 400
        
    file = request.files['file']
    print(f"Received file with name: {file.filename}")
    
    if file.filename == '':
        print("Error: Empty filename")
        return jsonify({'success': False, 'error': 'कोणतीही फाईल निवडलेली नाही'}), 400
        
    # Checking file extensions but allowing more flexibility
    valid_extensions = ('.xlsx', '.xls', '.XLSX', '.XLS')
    if not any(file.filename.endswith(ext) for ext in valid_extensions):
        print(f"Error: Invalid file extension: {file.filename}")
        return jsonify({'success': False, 'error': 'कृपया फक्त Excel फाईल (.xlsx, .xls) अपलोड करा'}), 400
    
    try:
        # Read the Excel file
        print("Reading Excel file...")
        df = pd.read_excel(file)
        
        # Print DataFrame info for debugging
        print(f"DataFrame columns: {df.columns.tolist()}")
        print(f"DataFrame first few rows: {df.head()}")
        
        # Check if this is our template format with title in first row
        # and headers in second row (index 0 and 1)
        if len(df) >= 2:
            print("Checking if this is our template format...")
            # First, check if the second row (index 1) contains our header values
            second_row = df.iloc[0].values
            print(f"Second row values: {second_row}")
            
            # Check if the first actual row has our header values
            header_values = ['विद्यार्थाचे नाव', 'अनुक्रमांक', 'इयत्ता', 'तुकडी', 'प्रवेश क्रमांक']
            matches = sum(1 for val in second_row if str(val) in header_values)
            print(f"Found {matches} matches in second row")
            
            if matches >= 3:  # If at least 3 matches, it's likely our template
                print("This appears to be our template format with headers in row 2")
                # Set the second row as headers
                df.columns = df.iloc[0]
                # Remove the second row
                df = df.iloc[1:].reset_index(drop=True)
                # Print updated DataFrame info
                print(f"Updated columns: {df.columns.tolist()}")
                print(f"Updated first few rows: {df.head()}")
        
        # Create a temporary copy of dataframe for processing
        working_df = df.copy()
        
        # Define possible column mappings based on our template
        marathi_to_english = {
            # Marathi display headers
            'विद्यार्थाचे नाव': 'name',
            'अनुक्रमांक': 'roll_number', 
            'इयत्ता': 'standard',
            'तुकडी': 'division',
            'प्रवेश क्रमांक': 'admission_number',
            
            # Old template headers - exact matches from provided templates
            'पावती क्र.': 'receipt_number', 
            'वर्ग': 'standard',
            'अ.क्र.': 'sr_no',
            'दिनांक': 'date',
            
            # Fee columns from regular fees template
            'शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प': 'fee_shaikshanik',
            'विद्याव्रत': 'fee_vidyavrat',
            'इमारत देखभाल व स्वच्छता शुल्क': 'fee_imarat',
            'संगणक पाचवी ते आठवी': 'fee_sanganak_5_8',
            'सेमी इंग्रजी माध्यम पाचवी ते आठवी': 'fee_semi_eng_5_8',
            'सेमी इंग्रजी माध्यम नववी ते दहावी': 'fee_semi_eng_9_10',
            'सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी': 'fee_hostel_new',
            'सरदार वस्तीगृह': 'fee_hostel_sardar',
            'शैक्षणिक साहित्य शुल्क': 'fee_sahity',
            'अनुसया मुलींचे वस्तीगृह': 'fee_hostel_anusaya',
            'एकूण': 'total_amount',
            
            # Fee columns from package fees template
            'स्पोकन इंग्लिश': 'fee_spoken_eng',
            'संगणक कोर्सेस': 'fee_computer_courses',
            'अटल कोर्सेस': 'fee_atal_courses',
            'तंत्र 6 वी 7 वी V1': 'fee_tantra_6_7',
            'तंत्र 8 वी ते 10 वी V1, V3': 'fee_tantra_8_10',
            'चित्रकला शिल्प': 'fee_art_sculpture',
            'संगीत गायन वादन नृत्य': 'fee_music_dance',
            'एकलव्य क्रीडा प्रबोधिनी': 'fee_sports',
            
            # Common variations
            'विद्यार्थी नाव': 'name',
            'विद्यार्थी': 'name',
            'नाव': 'name',
            'रोल नंबर': 'roll_number',
            'वर्ग/इयत्ता': 'standard',
            'क्रमांक': 'division'
        }
        
        # Check if columns are already in English format from our template
        english_fields = ['name', 'roll_number', 'standard', 'division', 'admission_number']
        found_english_columns = [col for col in df.columns if col in english_fields]
        print(f"Found English columns: {found_english_columns}")
        
        if len(found_english_columns) >= 2:
            # Columns are already in English format, use them directly
            print("Using existing English column names")
            working_df = df
        else:
            # Try to map Marathi columns to English
            print(f"Checking for Marathi columns...")
            required_marathi_columns = list(marathi_to_english.keys())
            found_columns = [col for col in df.columns if any(mar_col in str(col) for mar_col in required_marathi_columns)]
            print(f"Found columns that match required: {found_columns}")
            
            # We'll continue now even if we don't find all columns, as long as we find name column
            if not found_columns:
                print("Error: No matching columns found in Excel file")
                return jsonify({
                    'success': False, 
                    'error': 'अवैध Excel फाईल स्वरूप. टेम्पलेट डाउनलोड करा आणि त्याचा वापर करा.'
                }), 400
            
            # Rename columns for processing
            column_mapping = {}
            # First, map only primary student info fields
            core_fields = ['name', 'roll_number', 'standard', 'division', 'admission_number']
            remaining_cols = list(df.columns)
            
            for col in df.columns:
                for mar_col, eng_field in marathi_to_english.items():
                    if mar_col in str(col) and eng_field in core_fields:
                        # Only map main student fields and avoid duplicates
                        if eng_field not in column_mapping.values():
                            column_mapping[col] = eng_field
                            print(f"Mapping column: {col} -> {eng_field}")
                            if col in remaining_cols:
                                remaining_cols.remove(col)
                            break
            
            # If we found mappable columns, rename them
            if column_mapping:
                print(f"Renaming columns with mapping: {column_mapping}")
                working_df = df.rename(columns=column_mapping)
                print(f"Columns after renaming: {working_df.columns.tolist()}")
            else:
                print("Warning: No columns could be mapped for renaming")
        
        # Replace original df with working copy
        df = working_df
        
        # Process the data (add students to the database)
        students_added = 0
        for _, row in df.iterrows():
            # Skip rows with no name (likely header or empty rows)
            if 'name' not in row or pd.isna(row['name']) or str(row['name']).strip() == '':
                continue
                
            # Generate admission number if needed
            admission_number = None
            if 'admission_number' in row and not pd.isna(row['admission_number']):
                # Clean up date format from Excel if needed
                adm_val = str(row['admission_number'])
                if adm_val and adm_val.strip():
                    admission_number = adm_val.replace('/', '-')
            
            # If no admission number, create one with name and class
            if not admission_number:
                admission_number = f"{row['name'][:3]}-{row.get('standard', '')}-{row.get('division', '')}"
            
            # Check if student already exists
            existing_student = Student.query.filter_by(
                name=str(row['name']),
                standard=str(row.get('standard', '')),
                division=str(row.get('division', ''))
            ).first()
            
            if not existing_student:
                new_student = Student(
                    name=str(row['name']),
                    roll_number=str(row.get('roll_number', '')),
                    standard=str(row.get('standard', '')),
                    division=str(row.get('division', '')),
                    admission_number=admission_number
                )
                db.session.add(new_student)
                students_added += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{students_added} नवीन विद्यार्थी यशस्वीरित्या आयात केले'
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'फाईल प्रक्रिया करताना त्रुटी आली: {str(e)}'}), 400

@app.route('/api/upload/package_fee', methods=['POST'])
def upload_package_fee():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'कोणतीही फाईल आढळली नाही'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'कोणतीही फाईल निवडलेली नाही'}), 400
        
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'success': False, 'error': 'कृपया फक्त Excel फाईल (.xlsx, .xls) अपलोड करा'}), 400
    
    try:
        # Read the Excel file
        df = pd.read_excel(file)
        
        # Map Marathi column names to English field names exactly matching our template
        marathi_to_english = {
            # Core student fields
            'विद्यार्थाचे नाव': 'name',
            'अनुक्रमांक': 'roll_number', 
            'इयत्ता': 'standard',
            'तुकडी': 'division',
            'प्रवेश क्रमांक': 'admission_number',
            
            # Old template headers - exact matches from provided templates
            'पावती क्र.': 'receipt_number', 
            'वर्ग': 'standard',
            'अ.क्र.': 'sr_no',
            'दिनांक': 'date',
            
            # Fee columns from regular fees template
            'शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प': 'fee_shaikshanik',
            'विद्याव्रत': 'fee_vidyavrat',
            'इमारत देखभाल व स्वच्छता शुल्क': 'fee_imarat',
            'संगणक पाचवी ते आठवी': 'fee_sanganak_5_8',
            'सेमी इंग्रजी माध्यम पाचवी ते आठवी': 'fee_semi_eng_5_8',
            'सेमी इंग्रजी माध्यम नववी ते दहावी': 'fee_semi_eng_9_10',
            'सरदार व अनुसया वस्तीगृह प्रवेश फी नवीन विद्यार्थी': 'fee_hostel_new',
            'सरदार वस्तीगृह': 'fee_hostel_sardar',
            'शैक्षणिक साहित्य शुल्क': 'fee_sahity',
            'अनुसया मुलींचे वस्तीगृह': 'fee_hostel_anusaya',
            'एकूण': 'total_amount',
            
            # Common variations
            'विद्यार्थी नाव': 'name',
            'विद्यार्थी': 'name',
            'नाव': 'name',
            'रोल नंबर': 'roll_number',
            'वर्ग/इयत्ता': 'standard',
            'क्रमांक': 'division'
        }
        
        # Check if Marathi columns exist
        required_marathi_columns = list(marathi_to_english.keys())
        if not any(col in df.columns for col in required_marathi_columns):
            return jsonify({'success': False, 'error': 'अवैध Excel फाईल स्वरूप. टेम्पलेट डाउनलोड करा आणि त्याचा वापर करा.'}), 400
        
        # Rename columns for processing
        column_mapping = {}
        for mar_col, eng_field in marathi_to_english.items():
            if mar_col in df.columns:
                column_mapping[mar_col] = eng_field
        
        # If we found mappable columns, rename them
        if column_mapping:
            df = df.rename(columns=column_mapping)
        
        # Process the data (add students to the database)
        students_added = 0
        for _, row in df.iterrows():
            # Skip rows with no name (likely header or empty rows)
            if 'name' not in row or pd.isna(row['name']) or str(row['name']).strip() == '':
                continue
                
            # Generate admission number if needed
            admission_number = None
            if 'admission_number' in row and not pd.isna(row['admission_number']):
                # Clean up date format from Excel if needed
                adm_val = str(row['admission_number'])
                if adm_val and adm_val.strip():
                    admission_number = adm_val.replace('/', '-')
            
            # If no admission number, create one with name and class
            if not admission_number:
                admission_number = f"{row['name'][:3]}-{row.get('standard', '')}-{row.get('division', '')}"
            
            # Check if student already exists
            existing_student = Student.query.filter_by(
                name=str(row['name']),
                standard=str(row.get('standard', '')),
                division=str(row.get('division', ''))
            ).first()
            
            if not existing_student:
                new_student = Student(
                    name=str(row['name']),
                    roll_number=str(row.get('roll_number', '')),
                    standard=str(row.get('standard', '')),
                    division=str(row.get('division', '')),
                    admission_number=admission_number
                )
                db.session.add(new_student)
                students_added += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{students_added} नवीन विद्यार्थी यशस्वीरित्या आयात केले'
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': f'फाईल प्रक्रिया करताना त्रुटी आली: {str(e)}'}), 400

# Initialize database with default fee types
with app.app_context():
    db.create_all()
    
    # Check if fee types already exist
    if FeeType.query.count() == 0:
        # Create default fee types
        default_fee_types = [
            FeeType(name="शैक्षणिक शुल्क व गुणवत्ता विकास प्रकल्प", amount=750, category="नियमित फी"),
            FeeType(name="विद्याव्रत", amount=150, category="नियमित फी"),
            FeeType(name="इमारत देखभाल स्वच्छता शुल्क", amount=500, category="नियमित फी"),
            FeeType(name="संगणक प्रशिक्षण शुल्क", amount=400, category="नियमित फी"),
            FeeType(name="प्रवेश शुल्क", amount=100, category="पॅकेज फी"),
            FeeType(name="पुनर्प्रवेश शुल्क", amount=50, category="पॅकेज फी"),
            FeeType(name="गुणपत्रिका शुल्क", amount=40, category="पॅकेज फी"),
            FeeType(name="स्थलांतर प्रमाणपत्र शुल्क", amount=20, category="पॅकेज फी")
        ]
        
        for fee_type in default_fee_types:
            db.session.add(fee_type)
        
        db.session.commit()
