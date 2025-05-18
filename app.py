import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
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
@app.route('/')
def index():
    return render_template('index.html', school_name=app.config['SCHOOL_NAME'])

@app.route('/settings')
def settings():
    fee_types = FeeType.query.all()
    return render_template('settings.html', fee_types=fee_types, school_name=app.config['SCHOOL_NAME'])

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

@app.route('/api/collect_fee', methods=['POST'])
def collect_fee():
    data = request.json
    student_id = data['student_id']
    fee_details = data['fee_details']
    payment_mode = data['payment_mode']
    payment_reference = data.get('payment_reference', '')
    total_amount = data['total_amount']
    
    # Create a new receipt
    receipt = Receipt(
        student_id=student_id,
        payment_date=datetime.now(),
        total_amount=total_amount,
        payment_mode=payment_mode,
        payment_reference=payment_reference
    )
    
    db.session.add(receipt)
    db.session.flush()  # This assigns the ID to the receipt
    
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
    
    query = Receipt.query
    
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
            FeeType(name="प्रवेश शुल्क", amount=100, category="इतर फी"),
            FeeType(name="पुनर्प्रवेश शुल्क", amount=50, category="इतर फी"),
            FeeType(name="गुणपत्रिका शुल्क", amount=40, category="इतर फी"),
            FeeType(name="स्थलांतर प्रमाणपत्र शुल्क", amount=20, category="इतर फी")
        ]
        
        for fee_type in default_fee_types:
            db.session.add(fee_type)
        
        db.session.commit()
