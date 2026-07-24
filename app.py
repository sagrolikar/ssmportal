import os
import pandas as pd
import io
import uuid
import json
import openpyxl
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
from datetime import datetime
from flask import make_response
from sms_service import send_receipt_sms, validate_mobile_number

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
from models import Student, FeeType, FeePayment, Receipt, User, PurchaseOrder, PurchaseItem, PurchaseBill, StockItem, UtkarshProduction, UtkarshCanteenBill, UtkarshCustomer, UtkarshSale

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'कृपया लॉगिन करा'

@login_manager.user_loader
def load_user(user_id):
    try:
        # Try to get user by integer ID (fee management users)
        if user_id.isdigit():
            return User.query.get(int(user_id))
        else:
            # Get user by string username (organizational users)
            return User.query.filter_by(username=user_id).first()
    except:
        return None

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

def get_today_table_wise_collections():
    """Get today's fee collection by table/user with payment mode breakdown"""
    try:
        from datetime import datetime, date
        today = date.today()
        
        # Get today's collections grouped by user table_name and payment_mode
        collections = db.session.query(
            User.table_name,
            Receipt.payment_mode,
            db.func.sum(Receipt.total_amount).label('total_amount'),
            db.func.count(Receipt.id).label('receipt_count')
        ).join(Receipt, Receipt.created_by_user_id == User.id).filter(
            db.func.date(Receipt.payment_date) == today
        ).group_by(User.table_name, Receipt.payment_mode).all()
        
        # Format the results
        table_data = {}
        for collection in collections:
            table_name = collection.table_name or 'अज्ञात'
            payment_mode = collection.payment_mode or 'रोख'
            
            if table_name not in table_data:
                table_data[table_name] = {
                    'cash_amount': 0,
                    'online_amount': 0,
                    'total_receipts': 0
                }
            
            amount = float(collection.total_amount or 0)
            receipts = int(collection.receipt_count or 0)
            
            if payment_mode.lower() in ['cash', 'रोख']:
                table_data[table_name]['cash_amount'] += amount
            else:  # Online, Bank Transfer, etc.
                table_data[table_name]['online_amount'] += amount
            
            table_data[table_name]['total_receipts'] += receipts
        
        # Ensure all tables are represented
        for table in ['Table1', 'Table2', 'Table3', 'Admin']:
            if table not in table_data:
                table_data[table] = {
                    'cash_amount': 0,
                    'online_amount': 0,
                    'total_receipts': 0
                }
        
        return table_data
    except Exception as e:
        print(f"Error getting table-wise collections: {e}")
        return {
            'Table1': {'cash_amount': 0, 'online_amount': 0, 'total_receipts': 0},
            'Table2': {'cash_amount': 0, 'online_amount': 0, 'total_receipts': 0},
            'Table3': {'cash_amount': 0, 'online_amount': 0, 'total_receipts': 0},
            'Admin': {'cash_amount': 0, 'online_amount': 0, 'total_receipts': 0}
        }

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash(f'स्वागत {user.table_name}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('चुकीचे नाव किंवा पासवर्ड', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('यशस्वीरित्या लॉगआउट झाले', 'success')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    # Get school information from database or config - load directly from settings
    from config import load_school_settings
    school_settings = load_school_settings()
    
    school_info = {
        'name': school_settings.get('name', 'संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल जुनियर कॉलेज'),
        'logo': school_settings.get('logo', None),
        'address': school_settings.get('address', ''),
        'contact': school_settings.get('contact', ''),
        'established': school_settings.get('established', '')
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
    
    # Get today's table-wise collections
    table_collections = get_today_table_wise_collections()
    
    return jsonify({
        'total_collected': get_total_collected(),
        'total_payments': get_total_payments(),
        'total_students': get_total_students(),
        'target_percent': calculate_target_percent(),
        'monthly_collections': monthly_collections,
        'fee_type_distribution': fee_distribution,
        'table_collections': table_collections
    })

@app.route('/api/dashboard-stats')
@login_required
def get_dashboard_stats_new():
    """Get dashboard statistics with today's receipts count"""
    try:
        total_students = Student.query.count()
        total_receipts = Receipt.query.count()
        total_amount = db.session.query(db.func.sum(Receipt.total_amount)).scalar() or 0
        
        # Get today's receipts count
        today = datetime.now().date()
        today_receipts = Receipt.query.filter(
            db.func.date(Receipt.payment_date) == today
        ).count()
        
        stats = {
            'total_students': total_students,
            'total_receipts': total_receipts, 
            'total_amount': total_amount,
            'today_receipts': today_receipts,
            'monthly_target': 100000
        }
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search/receipts')
@login_required
def search_receipts():
    """Search receipts by query"""
    # Additional admin check for receipt management
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'केवळ Admin पावत्या शोधू शकतो!'}), 403
    query = request.args.get('query', '').strip()
    
    try:
        if not query:
            # Return recent receipts (last 20)
            receipts = Receipt.query.order_by(Receipt.payment_date.desc()).limit(20).all()
        else:
            # Search by receipt number or student name
            receipts = Receipt.query.join(Student).filter(
                db.or_(
                    Receipt.receipt_number.ilike(f'%{query}%'),
                    Student.name.ilike(f'%{query}%')
                )
            ).order_by(Receipt.payment_date.desc()).all()
        
        receipts_data = []
        for receipt in receipts:
            receipts_data.append({
                'id': receipt.id,
                'receipt_number': receipt.receipt_number,
                'student_name': receipt.student.name,
                'student_standard': receipt.student.standard,
                'student_division': receipt.student.division,
                'payment_date': receipt.payment_date.isoformat(),
                'total_amount': receipt.total_amount,
                'payment_mode': receipt.payment_mode,
                'created_by': receipt.created_by_user.table_name if receipt.created_by_user else 'Unknown'
            })
        
        return jsonify(receipts_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/settings', methods=['GET', 'POST'])
def settings():
    # Check if user is logged in as admin
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
        
    fee_types = FeeType.query.all()
    
    # Get school information directly from settings file
    from config import load_school_settings
    school_info = load_school_settings()
    
    return render_template('settings.html', 
                        fee_types=fee_types,
                        school_name=school_info.get('name', ''),
                        school_logo=school_info.get('logo', ''),
                        school_address=school_info.get('address', ''),
                        school_contact=school_info.get('contact', ''),
                        school_established=school_info.get('established', ''),
                        school_website=school_info.get('website', ''),
                        school_email=school_info.get('email', ''))

@app.route('/api/backup/download')
def download_backup():
    """Download complete database backup"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Admin login required'}), 401
    
    import tempfile
    import json
    from datetime import datetime
    
    try:
        # Create backup data
        backup_data = {
            'timestamp': datetime.now().isoformat(),
            'version': '1.0',
            'students': [],
            'fee_types': [],
            'users': [],
            'receipts': [],
            'fee_payments': [],
            'class_master': [],
            'division_master': []
        }
        
        # Export all data
        students = Student.query.all()
        for student in students:
            backup_data['students'].append({
                'name': student.name,
                'roll_number': student.roll_number,
                'standard': student.standard,
                'division': student.division,
                'admission_number': student.admission_number,
                'mobile_number': student.mobile_number,
                'created_at': student.created_at.isoformat() if student.created_at else None
            })
        
        fee_types = FeeType.query.all()
        for ft in fee_types:
            backup_data['fee_types'].append({
                'name': ft.name,
                'amount': float(ft.amount),
                'category': ft.category
            })
        
        users = User.query.all()
        for user in users:
            backup_data['users'].append({
                'username': user.username,
                'password_hash': user.password_hash,
                'table_name': user.table_name,
                'is_active': user.is_active,
                'is_admin': user.is_admin
            })
        
        receipts = Receipt.query.all()
        for receipt in receipts:
            backup_data['receipts'].append({
                'receipt_number': receipt.receipt_number,
                'fee_category': receipt.fee_category,
                'student_admission_number': receipt.student.admission_number,
                'payment_date': receipt.payment_date.isoformat() if receipt.payment_date else None,
                'total_amount': float(receipt.total_amount),
                'payment_mode': receipt.payment_mode,
                'payment_reference': receipt.payment_reference,
                'created_by_username': receipt.created_by_user.username if receipt.created_by_user else None
            })
        
        fee_payments = FeePayment.query.all()
        for payment in fee_payments:
            backup_data['fee_payments'].append({
                'student_admission_number': payment.student.admission_number,
                'fee_type_name': payment.fee_type.name,
                'amount': float(payment.amount),
                'payment_date': payment.payment_date.isoformat() if payment.payment_date else None,
                'receipt_number': payment.receipt.receipt_number,
                'created_by_username': payment.created_by_user.username if payment.created_by_user else None
            })
        
        # Class and Division masters (if tables exist)
        try:
            classes = ClassMaster.query.all()
            for cls in classes:
                backup_data['class_master'].append({'name': cls.name})
        except:
            pass
            
        try:
            divisions = DivisionMaster.query.all()
            for div in divisions:
                backup_data['division_master'].append({'name': div.name})
        except:
            pass
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
            temp_path = f.name
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"fee_management_backup_{timestamp}.json"
        
        response = send_file(temp_path, as_attachment=True, mimetype='application/json')
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        # Clean up temp file after some delay
        import threading
        def cleanup():
            import time
            time.sleep(5)  # Wait 5 seconds before cleanup
            try:
                os.unlink(temp_path)
            except:
                pass
        threading.Thread(target=cleanup).start()
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'Backup failed: {str(e)}'}), 500

@app.route('/api/backup/restore', methods=['POST'])
def restore_backup():
    """Restore database from backup file"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    if 'backup_file' not in request.files:
        return jsonify({'error': 'No backup file provided'}), 400
    
    file = request.files['backup_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Read and parse backup file
        backup_data = json.loads(file.read().decode('utf-8'))
        
        # Validate backup format
        required_keys = ['students', 'fee_types', 'users', 'receipts', 'fee_payments']
        if not all(key in backup_data for key in required_keys):
            return jsonify({'error': 'Invalid backup file format'}), 400
        
        # Clear existing data (be careful!)
        try:
            db.session.execute(db.text('DELETE FROM fee_payment'))
            db.session.execute(db.text('DELETE FROM receipt'))
            db.session.execute(db.text('DELETE FROM student'))
            db.session.execute(db.text('DELETE FROM fee_type'))
            db.session.execute(db.text('DELETE FROM "user"'))
            db.session.execute(db.text('DELETE FROM class_master'))
            db.session.execute(db.text('DELETE FROM division_master'))
        except Exception as e:
            # Some tables might not exist in all setups
            pass
        
        # Restore users first
        for user_data in backup_data['users']:
            user = User(
                username=user_data['username'],
                password_hash=user_data['password_hash'],
                table_name=user_data['table_name'],
                is_active=user_data['is_active'],
                is_admin=user_data['is_admin']
            )
            db.session.add(user)
        
        # Restore fee types
        for ft_data in backup_data['fee_types']:
            fee_type = FeeType(
                name=ft_data['name'],
                amount=ft_data['amount'],
                category=ft_data['category']
            )
            db.session.add(fee_type)
        
        # Restore students
        for student_data in backup_data['students']:
            student = Student(
                name=student_data['name'],
                roll_number=student_data['roll_number'],
                standard=student_data['standard'],
                division=student_data['division'],
                admission_number=student_data['admission_number'],
                mobile_number=student_data['mobile_number']
            )
            db.session.add(student)
        
        # Restore class and division masters (if available)
        if 'class_master' in backup_data:
            try:
                for cls_data in backup_data['class_master']:
                    cls = ClassMaster(name=cls_data['name'])
                    db.session.add(cls)
            except:
                pass
                
        if 'division_master' in backup_data:
            try:
                for div_data in backup_data['division_master']:
                    div = DivisionMaster(name=div_data['name'])
                    db.session.add(div)
            except:
                pass
        
        db.session.commit()
        
        # Create lookup dictionaries for foreign keys
        student_lookup = {s.admission_number: s for s in Student.query.all()}
        fee_type_lookup = {ft.name: ft for ft in FeeType.query.all()}
        user_lookup = {u.username: u for u in User.query.all()}
        
        # Restore receipts
        receipt_lookup = {}
        for receipt_data in backup_data['receipts']:
            student = student_lookup.get(receipt_data['student_admission_number'])
            user = user_lookup.get(receipt_data['created_by_username']) if receipt_data.get('created_by_username') else None
            
            if student:
                receipt = Receipt(
                    receipt_number=receipt_data['receipt_number'],
                    fee_category=receipt_data['fee_category'],
                    student_id=student.id,
                    payment_date=datetime.fromisoformat(receipt_data['payment_date']) if receipt_data['payment_date'] else datetime.now(),
                    total_amount=receipt_data['total_amount'],
                    payment_mode=receipt_data['payment_mode'],
                    payment_reference=receipt_data['payment_reference'],
                    created_by_user_id=user.id if user else None
                )
                db.session.add(receipt)
                db.session.flush()
                receipt_lookup[receipt_data['receipt_number']] = receipt
        
        # Restore fee payments
        for payment_data in backup_data['fee_payments']:
            student = student_lookup.get(payment_data['student_admission_number'])
            fee_type = fee_type_lookup.get(payment_data['fee_type_name'])
            receipt = receipt_lookup.get(payment_data['receipt_number'])
            user = user_lookup.get(payment_data['created_by_username']) if payment_data.get('created_by_username') else None
            
            if student and fee_type and receipt:
                payment = FeePayment(
                    student_id=student.id,
                    fee_type_id=fee_type.id,
                    amount=payment_data['amount'],
                    payment_date=datetime.fromisoformat(payment_data['payment_date']) if payment_data['payment_date'] else datetime.now(),
                    receipt_id=receipt.id,
                    created_by_user_id=user.id if user else None
                )
                db.session.add(payment)
        
        db.session.commit()
        
        # Get restore summary
        student_count = Student.query.count()
        receipt_count = Receipt.query.count()
        
        return jsonify({
            'success': True,
            'message': f'Backup restored successfully! {student_count} students, {receipt_count} receipts imported.',
            'summary': {
                'students': student_count,
                'receipts': receipt_count,
                'timestamp': backup_data.get('timestamp', 'Unknown')
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Restore failed: {str(e)}'}), 500

@app.route('/api/backup/offline-download')
def download_offline_backup():
    """Download offline-style instance folder backup"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Admin login required'}), 401
    
    import tempfile
    import sqlite3
    import shutil
    import os
    from datetime import datetime
    
    try:
        # Create temporary directory for offline backup
        temp_dir = tempfile.mkdtemp()
        instance_dir = os.path.join(temp_dir, 'instance')
        os.makedirs(instance_dir, exist_ok=True)
        
        # Create SQLite database with all data
        db_path = os.path.join(instance_dir, 'school_fees.db')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE student (
                id INTEGER PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                roll_number VARCHAR(20) NOT NULL,
                standard VARCHAR(10) NOT NULL,
                division VARCHAR(10) NOT NULL,
                admission_number VARCHAR(20) UNIQUE NOT NULL,
                mobile_number VARCHAR(15),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE fee_type (
                id INTEGER PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                amount DECIMAL(10,2) NOT NULL DEFAULT 0.0,
                category VARCHAR(50) DEFAULT 'नियमित फी',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE user (
                id INTEGER PRIMARY KEY,
                username VARCHAR(80) UNIQUE NOT NULL,
                password_hash VARCHAR(256) NOT NULL,
                table_name VARCHAR(50) NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                is_admin BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE receipt (
                id INTEGER PRIMARY KEY,
                receipt_number VARCHAR(20) UNIQUE,
                fee_category VARCHAR(50) DEFAULT 'नियमित फी',
                student_id INTEGER REFERENCES student(id),
                payment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                total_amount DECIMAL(10,2) NOT NULL,
                payment_mode VARCHAR(50) NOT NULL,
                payment_reference VARCHAR(100),
                created_by_user_id INTEGER REFERENCES user(id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE fee_payment (
                id INTEGER PRIMARY KEY,
                student_id INTEGER REFERENCES student(id),
                fee_type_id INTEGER REFERENCES fee_type(id),
                amount DECIMAL(10,2) NOT NULL,
                payment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                receipt_id INTEGER REFERENCES receipt(id),
                created_by_user_id INTEGER REFERENCES user(id)
            )
        ''')
        
        # Export data from current database
        students = Student.query.all()
        for student in students:
            cursor.execute('''
                INSERT INTO student (name, roll_number, standard, division, admission_number, mobile_number)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (student.name, student.roll_number, student.standard, student.division, 
                  student.admission_number, student.mobile_number))
        
        fee_types = FeeType.query.all()
        for ft in fee_types:
            cursor.execute('''
                INSERT INTO fee_type (name, amount, category)
                VALUES (?, ?, ?)
            ''', (ft.name, float(ft.amount), ft.category))
        
        users = User.query.all()
        for user in users:
            cursor.execute('''
                INSERT INTO user (username, password_hash, table_name, is_active, is_admin)
                VALUES (?, ?, ?, ?, ?)
            ''', (user.username, user.password_hash, user.table_name, 
                  int(user.is_active), int(user.is_admin)))
        
        receipts = Receipt.query.all()
        receipt_mapping = {}
        for receipt in receipts:
            # Find student ID in SQLite
            cursor.execute('SELECT id FROM student WHERE admission_number = ?', (receipt.student.admission_number,))
            student_row = cursor.fetchone()
            if student_row:
                student_id = student_row[0]
                
                # Find user ID in SQLite
                user_id = None
                if receipt.created_by_user:
                    cursor.execute('SELECT id FROM user WHERE username = ?', (receipt.created_by_user.username,))
                    user_row = cursor.fetchone()
                    if user_row:
                        user_id = user_row[0]
                
                cursor.execute('''
                    INSERT INTO receipt (receipt_number, fee_category, student_id, payment_date, 
                                       total_amount, payment_mode, payment_reference, created_by_user_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (receipt.receipt_number, receipt.fee_category, student_id,
                      receipt.payment_date.isoformat() if receipt.payment_date else None,
                      float(receipt.total_amount), receipt.payment_mode, receipt.payment_reference, user_id))
                
                receipt_mapping[receipt.id] = cursor.lastrowid
        
        fee_payments = FeePayment.query.all()
        for payment in fee_payments:
            # Get SQLite IDs
            cursor.execute('SELECT id FROM student WHERE admission_number = ?', (payment.student.admission_number,))
            student_row = cursor.fetchone()
            
            cursor.execute('SELECT id FROM fee_type WHERE name = ?', (payment.fee_type.name,))
            fee_type_row = cursor.fetchone()
            
            if student_row and fee_type_row and payment.receipt_id in receipt_mapping:
                user_id = None
                if payment.created_by_user:
                    cursor.execute('SELECT id FROM user WHERE username = ?', (payment.created_by_user.username,))
                    user_row = cursor.fetchone()
                    if user_row:
                        user_id = user_row[0]
                
                cursor.execute('''
                    INSERT INTO fee_payment (student_id, fee_type_id, amount, payment_date, 
                                           receipt_id, created_by_user_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (student_row[0], fee_type_row[0], float(payment.amount),
                      payment.payment_date.isoformat() if payment.payment_date else None,
                      receipt_mapping[payment.receipt_id], user_id))
        
        conn.commit()
        conn.close()
        
        # Copy school settings
        from config import load_school_settings
        school_settings = load_school_settings()
        settings_path = os.path.join(instance_dir, 'school_settings.json')
        with open(settings_path, 'w', encoding='utf-8') as f:
            json.dump(school_settings, f, ensure_ascii=False, indent=2)
        
        # Create tar.gz archive
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_name = f"instance_backup_{timestamp}"
        archive_path = shutil.make_archive(
            os.path.join(tempfile.gettempdir(), archive_name), 
            'gztar', 
            temp_dir
        )
        
        # Clean up temp directory
        shutil.rmtree(temp_dir)
        
        # Return file
        response = send_file(archive_path, as_attachment=True, mimetype='application/gzip')
        response.headers['Content-Disposition'] = f'attachment; filename="{archive_name}.tar.gz"'
        
        # Clean up archive after delay
        import threading
        def cleanup():
            import time
            time.sleep(10)
            try:
                os.unlink(archive_path)
            except:
                pass
        threading.Thread(target=cleanup).start()
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'Offline backup failed: {str(e)}'}), 500

@app.route('/api/backup/offline-restore', methods=['POST'])
def restore_offline_backup():
    """Restore from offline instance folder backup"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Admin login required'}), 401
    
    if 'backup_file' not in request.files:
        return jsonify({'error': 'No backup file provided'}), 400
    
    file = request.files['backup_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    import tempfile
    import tarfile
    import sqlite3
    import os
    
    try:
        # Save uploaded file
        temp_dir = tempfile.mkdtemp()
        upload_path = os.path.join(temp_dir, file.filename)
        file.save(upload_path)
        
        # Extract tar.gz
        extract_dir = os.path.join(temp_dir, 'extracted')
        os.makedirs(extract_dir)
        
        with tarfile.open(upload_path, 'r:gz') as tar:
            tar.extractall(extract_dir)
        
        # Find instance folder in extracted content
        instance_path = None
        for root, dirs, files in os.walk(extract_dir):
            if 'school_fees.db' in files:
                instance_path = root
                break
        
        if not instance_path:
            return jsonify({'error': 'Invalid backup: school_fees.db not found'}), 400
        
        # Read SQLite database
        db_path = os.path.join(instance_path, 'school_fees.db')
        sqlite_conn = sqlite3.connect(db_path)
        sqlite_conn.row_factory = sqlite3.Row
        sqlite_cursor = sqlite_conn.cursor()
        
        # Clear existing PostgreSQL data
        db.session.execute(db.text('DELETE FROM fee_payment'))
        db.session.execute(db.text('DELETE FROM receipt'))
        db.session.execute(db.text('DELETE FROM student'))
        db.session.execute(db.text('DELETE FROM fee_type'))
        db.session.execute(db.text('DELETE FROM "user"'))
        
        # Restore users
        sqlite_cursor.execute('SELECT * FROM user')
        users_data = sqlite_cursor.fetchall()
        for user_row in users_data:
            user = User(
                username=user_row['username'],
                password_hash=user_row['password_hash'],
                table_name=user_row['table_name'],
                is_active=bool(user_row['is_active']),
                is_admin=bool(user_row['is_admin'])
            )
            db.session.add(user)
        
        # Restore fee types
        sqlite_cursor.execute('SELECT * FROM fee_type')
        fee_types_data = sqlite_cursor.fetchall()
        for ft_row in fee_types_data:
            fee_type = FeeType(
                name=ft_row['name'],
                amount=ft_row['amount'],
                category=ft_row['category']
            )
            db.session.add(fee_type)
        
        # Restore students
        sqlite_cursor.execute('SELECT * FROM student')
        students_data = sqlite_cursor.fetchall()
        for student_row in students_data:
            student = Student(
                name=student_row['name'],
                roll_number=student_row['roll_number'],
                standard=student_row['standard'],
                division=student_row['division'],
                admission_number=student_row['admission_number'],
                mobile_number=student_row['mobile_number']
            )
            db.session.add(student)
        
        db.session.commit()
        
        # Create mappings for foreign keys
        user_mapping = {u.username: u for u in User.query.all()}
        student_mapping = {s.admission_number: s for s in Student.query.all()}
        fee_type_mapping = {ft.name: ft for ft in FeeType.query.all()}
        
        # Restore receipts
        receipt_mapping = {}
        sqlite_cursor.execute('SELECT * FROM receipt')
        receipts_data = sqlite_cursor.fetchall()
        for receipt_row in receipts_data:
            # Find student by ID in SQLite, then map to PostgreSQL
            sqlite_cursor.execute('SELECT admission_number FROM student WHERE id = ?', (receipt_row['student_id'],))
            student_admission = sqlite_cursor.fetchone()
            
            if student_admission and student_admission['admission_number'] in student_mapping:
                student = student_mapping[student_admission['admission_number']]
                
                # Find user
                user = None
                if receipt_row['created_by_user_id']:
                    sqlite_cursor.execute('SELECT username FROM user WHERE id = ?', (receipt_row['created_by_user_id'],))
                    user_username = sqlite_cursor.fetchone()
                    if user_username and user_username['username'] in user_mapping:
                        user = user_mapping[user_username['username']]
                
                receipt = Receipt(
                    receipt_number=receipt_row['receipt_number'],
                    fee_category=receipt_row['fee_category'],
                    student_id=student.id,
                    payment_date=datetime.fromisoformat(receipt_row['payment_date']) if receipt_row['payment_date'] else datetime.now(),
                    total_amount=receipt_row['total_amount'],
                    payment_mode=receipt_row['payment_mode'],
                    payment_reference=receipt_row['payment_reference'],
                    created_by_user_id=user.id if user else None
                )
                db.session.add(receipt)
                db.session.flush()
                receipt_mapping[receipt_row['id']] = receipt
        
        # Restore fee payments
        sqlite_cursor.execute('SELECT * FROM fee_payment')
        payments_data = sqlite_cursor.fetchall()
        for payment_row in payments_data:
            # Map SQLite IDs to PostgreSQL objects
            sqlite_cursor.execute('SELECT admission_number FROM student WHERE id = ?', (payment_row['student_id'],))
            student_admission = sqlite_cursor.fetchone()
            
            sqlite_cursor.execute('SELECT name FROM fee_type WHERE id = ?', (payment_row['fee_type_id'],))
            fee_type_name = sqlite_cursor.fetchone()
            
            if (student_admission and student_admission['admission_number'] in student_mapping and
                fee_type_name and fee_type_name['name'] in fee_type_mapping and
                payment_row['receipt_id'] in receipt_mapping):
                
                student = student_mapping[student_admission['admission_number']]
                fee_type = fee_type_mapping[fee_type_name['name']]
                receipt = receipt_mapping[payment_row['receipt_id']]
                
                # Find user
                user = None
                if payment_row['created_by_user_id']:
                    sqlite_cursor.execute('SELECT username FROM user WHERE id = ?', (payment_row['created_by_user_id'],))
                    user_username = sqlite_cursor.fetchone()
                    if user_username and user_username['username'] in user_mapping:
                        user = user_mapping[user_username['username']]
                
                payment = FeePayment(
                    student_id=student.id,
                    fee_type_id=fee_type.id,
                    amount=payment_row['amount'],
                    payment_date=datetime.fromisoformat(payment_row['payment_date']) if payment_row['payment_date'] else datetime.now(),
                    receipt_id=receipt.id,
                    created_by_user_id=user.id if user else None
                )
                db.session.add(payment)
        
        db.session.commit()
        sqlite_conn.close()
        
        # Restore school settings if available
        settings_path = os.path.join(instance_path, 'school_settings.json')
        if os.path.exists(settings_path):
            from config import save_school_settings
            with open(settings_path, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                save_school_settings(settings)
        
        # Clean up temp files
        shutil.rmtree(temp_dir)
        
        # Get summary
        student_count = Student.query.count()
        receipt_count = Receipt.query.count()
        
        return jsonify({
            'success': True,
            'message': f'Instance backup restored successfully! {student_count} students, {receipt_count} receipts imported.',
            'summary': {
                'students': student_count,
                'receipts': receipt_count,
                'type': 'offline_instance_backup'
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Offline restore failed: {str(e)}'}), 500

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

@app.route('/print_receipts')
def print_receipts():
    """Separate page for printing receipts"""
    return render_template('print_receipts.html', school_name=app.config['SCHOOL_NAME'])

@app.route('/api/class-wise-stats')
def get_class_wise_stats():
    """Get class-wise fee collection statistics for dashboard"""
    try:
        # Simple and fast query - get all students grouped by class
        students_by_class = db.session.query(
            Student.standard,
            db.func.count(Student.id).label('total_students')
        ).group_by(Student.standard).order_by(Student.standard).all()
        
        stats_list = []
        for stat in students_by_class:
            # Get count of students who have paid fees in this class
            paid_count = db.session.query(db.func.count(db.func.distinct(Receipt.student_id))).join(
                Student, Receipt.student_id == Student.id
            ).filter(Student.standard == stat.standard).scalar() or 0
            
            stats_list.append({
                'standard': stat.standard,
                'total_students': stat.total_students,
                'paid_students': paid_count
            })
        
        return jsonify({
            'success': True,
            'stats': stats_list
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/class_wise_fee_stats')
def get_class_wise_fee_stats():
    """Get class-wise fee collection statistics with percentages"""
    try:
        # Get all classes with student count and fee collection
        class_stats = db.session.query(
            Student.standard,
            db.func.count(Student.id).label('total_students'),
            db.func.coalesce(db.func.sum(Receipt.total_amount), 0).label('total_collected'),
            db.func.count(Receipt.id).label('total_receipts')
        ).outerjoin(
            Receipt, Student.id == Receipt.student_id
        ).group_by(Student.standard).all()
        
        # Calculate total collection for percentage calculation
        total_collection = sum([stat.total_collected for stat in class_stats])
        
        # Format results
        stats_data = []
        for stat in class_stats:
            percentage = (stat.total_collected / total_collection * 100) if total_collection > 0 else 0
            stats_data.append({
                'class': stat.standard,
                'total_students': stat.total_students,
                'total_collected': float(stat.total_collected),
                'total_receipts': stat.total_receipts,
                'percentage': round(percentage, 1)
            })
        
        # Sort by class
        stats_data.sort(key=lambda x: str(x['class']))
        
        return jsonify(stats_data)
        
    except Exception as e:
        print(f"Error getting class-wise stats: {str(e)}")
        return jsonify([])

@app.route('/api/receipts/recent', methods=['GET'])
def get_recent_receipts():
    """Get the most recent receipts"""
    try:
        receipts = db.session.query(
            Receipt.id,
            Receipt.receipt_number,
            Receipt.payment_date,
            Receipt.total_amount,
            Receipt.payment_mode,
            Receipt.fee_category,
            Student.name.label('student_name'),
            Student.standard.label('student_standard'),
            Student.division.label('student_division'),
            Student.roll_number.label('student_roll')
        ).join(
            Student, Receipt.student_id == Student.id
        ).order_by(
            Receipt.payment_date.desc()
        ).limit(25).all()
        
        receipts_data = []
        for receipt in receipts:
            receipts_data.append({
                'id': receipt.id,
                'receipt_number': receipt.receipt_number,
                'payment_date': receipt.payment_date.isoformat(),
                'total_amount': float(receipt.total_amount),
                'payment_mode': receipt.payment_mode,
                'fee_category': receipt.fee_category,
                'student_name': receipt.student_name,
                'student_standard': receipt.student_standard,
                'student_division': receipt.student_division,
                'student_roll': receipt.student_roll
            })
        
        return jsonify(receipts_data)
    except Exception as e:
        print(f"Error fetching recent receipts: {str(e)}")
        return jsonify([])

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

@app.route('/api/receipts/delete/<int:receipt_id>', methods=['DELETE'])
@login_required
def delete_receipt(receipt_id):
    """Delete a receipt and all associated fee payments"""
    try:
        # Check if user has permission (Admin or the user who created it)
        receipt = Receipt.query.get(receipt_id)
        if not receipt:
            return jsonify({'success': False, 'error': 'रसीद आढळली नाही'}), 404
        
        # Check permissions
        if not current_user.is_admin and receipt.created_by_user_id != current_user.id:
            return jsonify({'success': False, 'error': 'रसीद delete करण्याची परवानगी नाही'}), 403
        
        # Store receipt info for confirmation
        receipt_number = receipt.receipt_number
        student_name = receipt.student.name
        total_amount = receipt.total_amount
        
        # Delete all associated fee payments first (cascade should handle this, but let's be explicit)
        FeePayment.query.filter_by(receipt_id=receipt_id).delete()
        
        # Delete the receipt
        db.session.delete(receipt)
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': f'रसीद {receipt_number} ({student_name} - ₹{total_amount}) successfully delete केली',
            'deleted_receipt': {
                'receipt_number': receipt_number,
                'student_name': student_name,
                'amount': total_amount
            }
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error deleting receipt {receipt_id}: {e}")
        return jsonify({'success': False, 'error': f'रसीद delete करताना error: {str(e)}'}), 500

@app.route('/api/students/search', methods=['GET'])
def search_students():
    query = request.args.get('query', '')
    
    # Enhanced search for both Marathi and English
    # Support transliteration and partial matches
    search_terms = []
    
    # Add original query
    search_terms.append(query)
    
    # Enhanced English to Marathi transliteration mapping
    english_to_marathi = {
        # Common name patterns
        'ram': 'राम', 'shyam': 'श्याम', 'sita': 'सीता', 'gita': 'गीता',
        'amit': 'अमित', 'anil': 'अनिल', 'sunil': 'सुनील', 'ajay': 'अजय',
        'vijay': 'विजय', 'rajesh': 'राजेश', 'mahesh': 'महेश', 'suresh': 'सुरेश',
        'prakash': 'प्रकाश', 'akash': 'आकाश', 'ravi': 'रवी', 'kiran': 'किरण',
        'anjali': 'अंजली', 'kavita': 'कविता', 'sunita': 'सुनीता', 'rekha': 'रेखा',
        'seema': 'सीमा', 'priya': 'प्रिया', 'maya': 'माया', 'asha': 'आशा',
        
        # Individual characters
        'a': 'अ', 'aa': 'आ', 'i': 'इ', 'ii': 'ई', 'u': 'उ', 'uu': 'ऊ',
        'e': 'ए', 'ai': 'ऐ', 'o': 'ओ', 'au': 'औ',
        'k': 'क', 'kh': 'ख', 'g': 'ग', 'gh': 'घ', 'ch': 'च', 'chh': 'छ',
        'j': 'ज', 'jh': 'झ', 't': 'त', 'th': 'थ', 'd': 'द', 'dh': 'ध',
        'n': 'न', 'p': 'प', 'ph': 'फ', 'b': 'ब', 'bh': 'भ', 'm': 'म',
        'y': 'य', 'r': 'र', 'l': 'ल', 'v': 'व', 'w': 'व', 'sh': 'श',
        's': 'स', 'h': 'ह'
    }
    
    # Build flexible search query with transliteration
    search_conditions = []
    
    # Check if query is a number (class search)
    if query.strip().isdigit():
        # If it's a number, prioritize exact standard match
        search_conditions.extend([
            Student.standard == query.strip(),
        ])
        # Also search in names for numbers
        search_conditions.extend([
            Student.name.like(f'%{query}%')
        ])
    else:
        # Original query variations for text search
        for term in [query.lower(), query.upper(), query.title()]:
            if term:
                search_conditions.extend([
                    Student.name.like(f'%{term}%'),
                    Student.roll_number.like(f'%{term}%'),
                    Student.admission_number.like(f'%{term}%'),
                    Student.standard.like(f'%{term}%'),
                    Student.division.like(f'%{term}%')
                ])
    
    # Add transliterated terms
    query_lower = query.lower().strip()
    if query_lower in english_to_marathi:
        marathi_term = english_to_marathi[query_lower]
        search_conditions.extend([
            Student.name.like(f'%{marathi_term}%'),
            Student.roll_number.like(f'%{marathi_term}%'),
            Student.admission_number.like(f'%{marathi_term}%')
        ])
    
    # Check for partial matches in common names
    for eng_name, marathi_name in english_to_marathi.items():
        if eng_name in query_lower or query_lower in eng_name:
            search_conditions.extend([
                Student.name.like(f'%{marathi_name}%')
            ])
    
    # Execute search with OR conditions
    students = Student.query.filter(
        db.or_(*search_conditions) if search_conditions else Student.id > 0
    ).limit(50).all()
    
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
    
    # Get roll number - generate if empty or not provided
    roll_number = data.get('roll_number', '').strip()
    if not roll_number:
        # Generate roll number based on existing students count + 1
        existing_count = Student.query.count()
        roll_number = str(existing_count + 1).zfill(3)
    
    # Get admission number - generate if empty or not provided
    admission_number = data.get('admission_number', '').strip()
    if not admission_number:
        # Generate admission number in format: {standard}{division}-{roll_number}
        standard = data['standard']
        division = data['division']
        admission_number = f"{standard}{division}-{roll_number}"
    
    new_student = Student(
        name=data['name'],
        roll_number=roll_number,
        standard=data['standard'],
        division=data['division'],
        admission_number=admission_number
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
    
@app.route('/api/students/<int:student_id>', methods=['GET'])
def get_student(student_id):
    """Get a student by ID for editing"""
    try:
        student = Student.query.get(student_id)
        if not student:
            return jsonify({'success': False, 'error': 'विद्यार्थी आढळला नाही'}), 404
        
        # Return student information
        return jsonify({
            'id': student.id,
            'name': student.name,
            'roll_number': student.roll_number,
            'admission_number': student.admission_number,
            'standard': student.standard,
            'division': student.division
        })
    except Exception as e:
        app.logger.error(f"Error getting student: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/students/update/<int:student_id>', methods=['POST'])
def update_student(student_id):
    """Update a student's information"""
    try:
        student = Student.query.get(student_id)
        if not student:
            return jsonify({'success': False, 'error': 'विद्यार्थी आढळला नाही'}), 404
        
        # Get data from request
        data = request.json
        
        # Update student fields
        student.name = data.get('name', student.name)
        student.roll_number = data.get('roll_number', student.roll_number)
        student.standard = data.get('standard', student.standard)
        student.division = data.get('division', student.division)
        student.admission_number = data.get('admission_number', student.admission_number)
        
        # Save changes
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'विद्यार्थी माहिती यशस्वीरित्या अपडेट केली गेली'
        })
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error updating student: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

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
        
@app.route('/api/fee-records/delete-all', methods=['DELETE'])
def delete_all_fee_records():
    """Delete all fee records (receipts and payments) but keep students"""
    try:
        # Count total receipts and payments for response
        total_receipts = Receipt.query.count()
        total_payments = FeePayment.query.count()
        
        if total_receipts == 0 and total_payments == 0:
            return jsonify({'success': False, 'error': 'कोणतेही फी रेकॉर्ड नाही'}), 404
        
        # First delete all fee payments
        FeePayment.query.delete()
        
        # Then delete all receipts
        Receipt.query.delete()
        
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': f'एकूण {total_receipts} पावत्या आणि {total_payments} फी पेमेंट रेकॉर्ड हटवले गेले. विद्यार्थी डेटा कायम आहे.',
            'receipts_deleted': total_receipts,
            'payments_deleted': total_payments
        })
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting fee records: {e}")
        return jsonify({'success': False, 'error': 'फी रेकॉर्ड हटवताना त्रुटी आली'}), 500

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
    payment_date_str = data.get('payment_date')  # Custom payment date for online payments
    total_amount = data['total_amount']
    fee_category = data.get('fee_category', "नियमित फी")  # Default to regular fee if not specified
    
    # Parse payment date if provided, otherwise use current datetime
    if payment_date_str and payment_mode == 'ऑनलाइन':
        try:
            # Convert date string to datetime (assuming YYYY-MM-DD format)
            from datetime import datetime as dt
            payment_datetime = dt.strptime(payment_date_str, '%Y-%m-%d')
        except ValueError:
            payment_datetime = datetime.now()
    else:
        payment_datetime = datetime.now()
    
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
        payment_date=payment_datetime,
        total_amount=total_amount,
        payment_mode=payment_mode,
        payment_reference=payment_reference,
        fee_category=fee_category,
        created_by_user_id=current_user.id if current_user.is_authenticated else None  # Track which user/table created this receipt
    )
    
    db.session.add(receipt)
    db.session.flush()  # This assigns the ID to the receipt
    
    # Generate the unique receipt number
    receipt_number = receipt.generate_receipt_number()
    
    # Save the receipt number to database immediately
    db.session.flush()
    
    # Create fee payments
    for fee in fee_details:
        fee_payment = FeePayment(
            student_id=student_id,
            fee_type_id=fee['fee_type_id'],
            amount=fee['amount'],
            receipt_id=receipt.id,
            payment_date=payment_datetime,
            created_by_user_id=current_user.id if current_user.is_authenticated else None  # Track which user/table created this payment
        )
        db.session.add(fee_payment)
    
    db.session.commit()
    
    # Send SMS if mobile number is provided
    mobile_number = data.get('mobile_number')
    sms_sent = False
    if mobile_number and validate_mobile_number(mobile_number):
        try:
            sms_sent = send_receipt_sms(
                student_name=student.name,
                mobile_number=mobile_number,
                receipt_number=receipt.receipt_number,
                total_amount=receipt.total_amount,
                fee_category=receipt.fee_category,
                school_name=app.config['SCHOOL_NAME']
            )
        except Exception as e:
            print(f"SMS sending failed: {str(e)}")
    
    return jsonify({
        'receipt_id': receipt.id,
        'receipt_number': receipt_number,
        'fee_category': fee_category,
        'sms_sent': sms_sent,
        'success': True
    })

@app.route('/api/send_sms', methods=['POST'])
def send_sms_api():
    """Send SMS manually"""
    try:
        data = request.get_json()
        mobile_number = data.get('mobile_number')
        student_name = data.get('student_name')
        message_type = data.get('message_type', 'test')
        
        if not mobile_number or not validate_mobile_number(mobile_number):
            return jsonify({'success': False, 'error': 'अवैध मोबाइल नंबर'})
        
        if message_type == 'test':
            message = f"हॅलो {student_name}, ही {app.config['SCHOOL_NAME']} कडून चाचणी संदेश आहे."
        else:
            message = f"प्रिय {student_name}, तुमची फी भरणी यशस्वी झाली आहे. धन्यवाद!"
        
        # Send SMS
        sms_sent = send_receipt_sms(
            student_name=student_name,
            mobile_number=mobile_number,
            receipt_number='TEST',
            total_amount=0,
            fee_category='चाचणी',
            school_name=app.config['SCHOOL_NAME']
        )
        
        return jsonify({
            'success': sms_sent,
            'message': 'SMS यशस्वीपणे पाठवली गेली' if sms_sent else 'SMS पाठवताना त्रुटी'
        })
        
    except Exception as e:
        print(f"SMS API error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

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
    
    # Always show dual receipt format
    return render_template(
        'receipt_simple.html',
        receipt=receipt,
        student=student,
        fee_details=fee_details,
        school_name=app.config['SCHOOL_NAME'],
        school_website=app.config['SCHOOL_WEBSITE'],
        school_email=app.config['SCHOOL_EMAIL'],
        school_contact=app.config['SCHOOL_CONTACT']
    )

@app.route('/reports')
def reports():
    return render_template('reports.html', school_name=app.config['SCHOOL_NAME'])

@app.route('/api/reports/collections', methods=['GET'])
def get_collections_report():
    # Get parameters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    report_type = request.args.get('report_type')
    
    # Check if this is online payments report request
    if report_type == 'online-payments':
        return jsonify(get_online_payments_report_data({
            'start_date': start_date,
            'end_date': end_date
        }))
    
    # Build query for regular collections report
    query = db.session.query(
        Receipt.receipt_number,
        Receipt.payment_date,
        Receipt.total_amount,
        Receipt.payment_mode,
        Student.name.label('student_name'),
        Student.admission_number
    ).join(Student)
    
    # Apply filters
    if start_date:
        query = query.filter(Receipt.payment_date >= datetime.strptime(start_date, '%Y-%m-%d'))
    if end_date:
        query = query.filter(Receipt.payment_date <= datetime.strptime(end_date, '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get results
    receipts = query.order_by(Receipt.payment_date.desc()).all()
    
    # Prepare data for response
    result = []
    for receipt in receipts:
        result.append({
            'पावती क्र.': receipt.receipt_number,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'विद्यार्थाचे नाव': receipt.student_name,
            'प्रवेश क्र.': receipt.admission_number,
            'रक्कम (₹)': f"₹{receipt.total_amount:,.2f}",
            'पद्धत': receipt.payment_mode
        })
    
    return jsonify(result)



@app.route('/api/reports/fee_types', methods=['GET'])
def get_fee_types_report():
    # Get parameters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Build query to get summary by fee type
    query = db.session.query(
        FeeType.name,
        FeeType.category,
        db.func.sum(FeePayment.amount).label('total_amount'),
        db.func.count(FeePayment.id).label('num_payments')
    ).join(
        FeeType, FeePayment.fee_type_id == FeeType.id
    ).join(
        Receipt, FeePayment.receipt_id == Receipt.id
    ).group_by(
        FeeType.id
    )
    
    # Apply filters
    if start_date:
        query = query.filter(Receipt.payment_date >= datetime.strptime(start_date, '%Y-%m-%d'))
    if end_date:
        query = query.filter(Receipt.payment_date <= datetime.strptime(end_date, '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get results
    fee_data = query.order_by(FeeType.category).all()
    
    # Prepare data for response
    result = []
    for fee in fee_data:
        result.append({
            'फी प्रकार': fee.name,
            'श्रेणी': fee.category,
            'एकूण रक्कम (₹)': f"₹{fee.total_amount:,.2f}",
            'पावत्या': fee.num_payments
        })
    
    return jsonify(result)

@app.route('/api/reports/class', methods=['GET'])
def get_class_report():
    # Get parameters
    standard = request.args.get('standard')
    division = request.args.get('division')
    
    print(f"=== CLASS REPORT API CALLED ===")
    print(f"Standard: {standard}, Division: {division}")
    
    if not standard:
        return jsonify({'error': 'वर्ग निवडा'}), 400
    
    # Build query to get students by class
    query = Student.query.filter_by(standard=standard)
    
    # Apply division filter if provided
    if division:
        # Map English alphabet divisions to Devanagari if needed
        division_map = {
            'A': 'अ',
            'B': 'ब',
            'C': 'क',
            'D': 'ड',
            'E': 'इ'
        }
        
        # Convert English alphabet to Devanagari if it matches
        if division in division_map:
            devanagari_division = division_map[division]
            # Search by both English and Devanagari with or without trailing spaces
            query = query.filter(
                (Student.division.like(f"{division}%")) | 
                (Student.division.like(f"{devanagari_division}%"))
            )
        else:
            # For other divisions like MT, ET, etc.
            query = query.filter(Student.division == division)
    
    # Get results
    students = query.order_by(Student.name).all()
    print(f"Found {len(students)} students")
    
    # Get all regular fee types for dynamic columns
    regular_fee_types = FeeType.query.filter_by(category="नियमित फी").order_by(FeeType.name).all()
    print(f"Found {len(regular_fee_types)} regular fee types:")
    for fee_type in regular_fee_types:
        print(f"  - {fee_type.name} (₹{fee_type.amount})")
    
    # Prepare data for response - only students who have paid fees
    result = []
    for student in students:
        # Calculate total fees paid
        total_paid = db.session.query(db.func.sum(Receipt.total_amount)).filter_by(student_id=student.id).scalar() or 0
        
        # Only include students who have actually paid fees (total_paid > 0)
        if total_paid > 0:
            # Get latest receipt
            latest_receipt = Receipt.query.filter_by(student_id=student.id).order_by(Receipt.payment_date.desc()).first()
            latest_date = latest_receipt.payment_date.strftime('%d-%m-%Y') if latest_receipt else 'कोणतीही पावती नाही'
            
            # Build basic student data
            student_data = {
                'प्रवेश क्र.': student.admission_number,
                'विद्यार्थाचे नाव': student.name,
                'वर्ग': student.standard,
                'तुकडी': student.division,
                'शेवटची पावती': latest_date
            }
            
            # Add dynamic columns for each fee type
            student_total = 0
            for fee_type in regular_fee_types:
                # Get total amount paid for this specific fee type by this student
                fee_amount = db.session.query(db.func.sum(FeePayment.amount)).filter_by(
                    student_id=student.id,
                    fee_type_id=fee_type.id
                ).scalar() or 0
                
                student_data[fee_type.name] = f"₹{fee_amount:,.2f}" if fee_amount > 0 else "₹0"
                student_total += fee_amount
                
                if fee_amount > 0:
                    print(f"Student {student.name}: {fee_type.name} = ₹{fee_amount}")
            
            # Add total column
            student_data['एकूण भरलेली फी'] = f"₹{student_total:,.2f}"
            
            result.append(student_data)
    
    print(f"Returning {len(result)} student records with fee breakdowns")
    return jsonify(result)

# PDF report generation
@app.route('/generate_pdf_report', methods=['GET'])
@app.route('/api/reports/pdf', methods=['GET'])
def generate_pdf_report():
    report_type = request.args.get('type', 'collections')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    standard = request.args.get('standard')
    division = request.args.get('division')
    
    # Get parameters for querying
    params = {}
    if start_date:
        params['start_date'] = start_date
    if end_date:
        params['end_date'] = end_date
    if standard:
        params['standard'] = standard
    if division:
        params['division'] = division
        
    # Get appropriate data for the report type
    if report_type == 'collections':
        report_data = get_collections_report_data(params)
        template = 'pdf/collections_report.html'
        title = 'पावती अहवाल'
    elif report_type == 'fee_types':
        report_data = get_fee_types_report_data(params)
        template = 'pdf/fee_types_report.html'
        title = 'फी प्रकार अहवाल'
    elif report_type == 'regular-fee':
        report_data = get_fee_category_report_data(params, 'नियमित फी')
        template = 'pdf/category_report.html'
        title = 'नियमित फी अहवाल'
    elif report_type == 'package-fee':
        report_data = get_fee_category_report_data(params, 'पॅकेज फी')
        template = 'pdf/category_report.html'
        title = 'पॅकेज फी अहवाल'
    elif report_type == 'class':
        if not standard:
            return jsonify({'error': 'वर्ग निवडा'}), 400
        report_data = get_class_report_data(params)
        template = 'pdf/class_report.html'
        title = f'वर्ग {standard}{division or ""} अहवाल'
    else:
        return jsonify({'error': 'अवैध अहवाल प्रकार'}), 400
    
    # Get date range for header
    date_info = get_date_range_text(start_date, end_date)
    
    # Get school information from config
    school_name = app.config.get('SCHOOL_NAME', 'संस्कृती संवर्धन मंडळ')
    school_address = app.config.get('SCHOOL_ADDRESS', '')
    school_logo = app.config.get('SCHOOL_LOGO', None)
    
    # Generate class info text for class reports
    if report_type == 'class':
        class_info_text = f"वर्ग: {standard} {division}" if division else f"वर्ग: {standard}"
    
    # Render the HTML for the report
    html = render_template(
        template,
        title=title,
        date_info=date_info,
        data=report_data,
        class_info=class_info_text if report_type == 'class' else None,
        school_name=school_name,
        school_address=school_address,
        school_logo=school_logo
    )
    
    # Generate PDF
    import weasyprint
    pdf = weasyprint.HTML(string=html).write_pdf()
    
    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename={report_type}_report.pdf'
    
    return response

# Excel report generation
@app.route('/api/reports/export', methods=['GET'])
def export_report_excel():
    """Generate Excel reports for different report types"""
    import xlsxwriter
    import io
    import openpyxl
    import openpyxl.styles
    import openpyxl.utils
    import pandas as pd
    from flask import send_file
    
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
    elif report_type == 'online-payments':
        # Get only online payment data
        report_data = get_online_payments_report_data(params)
        filename = 'online_payments_report.xlsx'
        sheet_name = 'ऑनलाइन पेमेंट अहवाल'
    elif report_type == 'class':
        # For class reports, we need to generate individual fee type columns
        # Get students by class and division first
        query = Student.query.filter_by(standard=standard)
        if division:
            if division in ['A', 'B', 'C', 'D', 'E']:
                division_map = {'A': 'अ', 'B': 'ब', 'C': 'क', 'D': 'ड', 'E': 'इ'}
                if division in division_map:
                    devanagari_division = division_map[division]
                    query = query.filter(
                        (Student.division.like(f"{division}%")) | 
                        (Student.division.like(f"{devanagari_division}%"))
                    )
            else:
                query = query.filter(Student.division == division)
        
        students = query.order_by(Student.name).all()
        
        # Get all regular fee types for dynamic columns
        regular_fee_types = FeeType.query.filter_by(category="नियमित फी").order_by(FeeType.name).all()
        
        # First pass: identify which fee types have any payments
        fee_types_with_payments = set()
        for student in students:
            for fee_type in regular_fee_types:
                fee_amount = db.session.query(db.func.sum(FeePayment.amount)).filter_by(
                    student_id=student.id,
                    fee_type_id=fee_type.id
                ).scalar() or 0
                if fee_amount > 0:
                    fee_types_with_payments.add(fee_type.name)
        
        # Filter fee types to only those with payments
        active_fee_types = [ft for ft in regular_fee_types if ft.name in fee_types_with_payments]
        print(f"Active fee types with payments: {[ft.name for ft in active_fee_types]}")
        
        # Build report data with individual fee columns
        report_data = []
        print(f"Building Excel data for {len(students)} students")
        
        for student in students:
            total_paid = db.session.query(db.func.sum(Receipt.total_amount)).filter_by(student_id=student.id).scalar() or 0
            
            if total_paid > 0:  # Only include students who have paid fees
                latest_receipt = Receipt.query.filter_by(student_id=student.id).order_by(Receipt.payment_date.desc()).first()
                latest_date = latest_receipt.payment_date.strftime('%d-%m-%Y') if latest_receipt else 'कोणतीही पावती नाही'
                
                # Build basic student data
                student_data = {
                    'प्रवेश क्र.': student.admission_number,
                    'विद्यार्थाचे नाव': student.name,
                    'वर्ग': student.standard,
                    'तुकडी': student.division,
                    'शेवटची पावती': latest_date
                }
                
                # Add dynamic columns for each fee type that has payments
                student_total = 0
                for fee_type in active_fee_types:
                    fee_amount = db.session.query(db.func.sum(FeePayment.amount)).filter_by(
                        student_id=student.id,
                        fee_type_id=fee_type.id
                    ).scalar() or 0
                    
                    student_data[fee_type.name] = fee_amount  # Store as number for Excel formatting
                    student_total += fee_amount
                    
                    if fee_amount > 0:
                        print(f"Student {student.name}: {fee_type.name} = ₹{fee_amount}")
                
                # Add total column
                student_data['एकूण भरलेली फी'] = student_total
                report_data.append(student_data)
                
        print(f"Generated Excel data for {len(report_data)} students with fee breakdowns")
        if report_data:
            print(f"Sample data keys: {list(report_data[0].keys())}")
        
        filename = f'class_{standard}_{division}_report.xlsx'
        sheet_name = 'वर्ग निहाय अहवाल'
    else:
        return jsonify({'success': False, 'error': 'अवैध अहवाल प्रकार'}), 400
    
    # For fee category reports, use the same logic as below
    
    # For other report types, use simple pandas DataFrame export
    output = io.BytesIO()
    
    # Clean data for pandas compatibility - convert currency strings to numbers and handle complex data
    clean_data = []
    
    # For online payments report, filter out fee types with zero amounts
    if report_type == 'online-payments' and report_data:
        # First, identify fee type columns that have non-zero amounts across all records
        static_columns = ['ऑनलाइन पेमेंट क्र.', 'पावती क्र.', 'प्रवेश क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक', 'पेमेंट मोड', 'रेफरन्स नंबर', 'फी प्रकार', 'एकूण रक्कम']
        fee_columns_with_amounts = set()
        
        # Check which fee columns have non-zero amounts
        for row in report_data:
            for key, value in row.items():
                if key not in static_columns:
                    amount = 0
                    if isinstance(value, (int, float)):
                        amount = value
                    elif isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit():
                        amount = float(value)
                    
                    if amount > 0:
                        fee_columns_with_amounts.add(key)
        
        print(f"Fee columns with amounts: {fee_columns_with_amounts}")
        
        # Filter the data to only include columns with amounts
        for row in report_data:
            clean_row = {}
            for key, value in row.items():
                # Always include static columns
                if key in static_columns:
                    clean_row[key] = value if value is not None else ""
                # Only include fee columns that have amounts
                elif key in fee_columns_with_amounts:
                    if isinstance(value, str) and value.startswith('₹'):
                        clean_value = value.replace('₹', '').replace(',', '')
                        try:
                            clean_row[key] = float(clean_value)
                        except ValueError:
                            clean_row[key] = 0.0
                    else:
                        clean_row[key] = value if value is not None else 0
            clean_data.append(clean_row)
    else:
        # Original logic for other report types
        for row in report_data:
            clean_row = {}
            for key, value in row.items():
                # Handle currency values like '₹65,950.00'
                if isinstance(value, str) and value.startswith('₹'):
                    # Remove currency symbol and commas, then convert to float
                    clean_value = value.replace('₹', '').replace(',', '')
                    try:
                        clean_row[key] = float(clean_value)
                    except ValueError:
                        clean_row[key] = 0.0
                # Handle complex data types (lists, dicts) by converting to string
                elif isinstance(value, (list, dict)):
                    if isinstance(value, list):
                        # If it's a list of dicts with name/amount, format nicely
                        if value and isinstance(value[0], dict) and 'name' in value[0]:
                            clean_row[key] = ', '.join([f"{item['name']}: ₹{item['amount']}" for item in value])
                        else:
                            clean_row[key] = str(value) if value else ""
                    else:
                        clean_row[key] = str(value) if value else ""
                else:
                    # Ensure numeric values are properly handled
                    clean_row[key] = value if value is not None else 0
            clean_data.append(clean_row)
    
    # Create DataFrame from cleaned data
    # Debug log for class reports
    app.logger.debug(f"Excel export data: {clean_data}")
    
    # Handle non-empty data
    df = pd.DataFrame(clean_data)
    
    # Create a new workbook directly
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    
    # Add report title and date range
    title_cell = worksheet.cell(row=1, column=1)
    if 'नियमित' in sheet_name:
        title_cell.value = "नियमित फी दैनिक अहवाल"
    elif 'पॅकेज' in sheet_name:
        title_cell.value = "पॅकेज फी दैनिक अहवाल"
    elif 'वर्गनिहाय' in sheet_name:
        title_cell.value = "वर्गनिहाय फी अहवाल"
    else:
        title_cell.value = sheet_name
    title_cell.font = openpyxl.styles.Font(bold=True, size=14)
    title_cell.alignment = openpyxl.styles.Alignment(horizontal="center")
    
    # Add date range in row 2
    from datetime import datetime
    today = datetime.now().strftime('%d-%m-%Y')
    date_cell = worksheet.cell(row=2, column=1)
    date_cell.value = f"दिनांक: {today}"
    date_cell.font = openpyxl.styles.Font(bold=True, size=11)
    date_cell.alignment = openpyxl.styles.Alignment(horizontal="right")
    
    # Merge title cell across columns
    if len(df.columns) > 1:
        worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(df.columns))
        worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(df.columns))
    
    # Add headers with styling (now starting from row 4)
    header_row = 4
    worksheet.row_dimensions[header_row].height = 35  # Increase header row height for wrap text
    
    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = worksheet.cell(row=header_row, column=col_idx)
        cell.value = col_name
        # Header styling - grey background, bold, smaller font, text wrap
        cell.font = openpyxl.styles.Font(bold=True, size=9)
        cell.fill = openpyxl.styles.PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
        cell.alignment = openpyxl.styles.Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = openpyxl.styles.Border(
            left=openpyxl.styles.Side(style='thin'),
            right=openpyxl.styles.Side(style='thin'),
            top=openpyxl.styles.Side(style='thin'),
            bottom=openpyxl.styles.Side(style='thin')
        )
    
    # Add data with styling (starting from row 5 after title and headers)
    for row_idx, row in enumerate(clean_data, start=5):
        for col_idx, (key, value) in enumerate(row.items(), start=1):
            cell = worksheet.cell(row=row_idx, column=col_idx)
            
            # Apply common styling to all data cells
            cell.font = openpyxl.styles.Font(size=9)  # Smaller font for data
            cell.border = openpyxl.styles.Border(
                left=openpyxl.styles.Side(style='thin'),
                right=openpyxl.styles.Side(style='thin'),
                top=openpyxl.styles.Side(style='thin'),
                bottom=openpyxl.styles.Side(style='thin')
            )
            
            # Format based on field type
            if (key == 'एकूण रक्कम' or 'फी' in key) and isinstance(value, (int, float)):
                cell.value = value
                cell.number_format = '₹#,##0.00'
                cell.alignment = openpyxl.styles.Alignment(horizontal="right")
            elif 'दिनांक' in str(key) or 'तारीख' in str(key):
                # Handle date formatting
                if isinstance(value, str) and value:
                    try:
                        # Try to parse the date string in DD-MM-YYYY format
                        from datetime import datetime
                        if '-' in value and len(value.split('-')) == 3:
                            # Handle DD-MM-YYYY format
                            parsed_date = datetime.strptime(value, '%d-%m-%Y')
                            cell.value = parsed_date
                            cell.number_format = 'DD/MM/YYYY'
                        elif '/' in value:
                            parsed_date = datetime.strptime(value, '%d/%m/%Y')
                            cell.value = parsed_date
                            cell.number_format = 'DD/MM/YYYY'
                        else:
                            # If it's just a string date, keep as text
                            cell.value = value
                    except Exception as e:
                        # If date parsing fails, keep as text
                        cell.value = value
                else:
                    cell.value = value
                cell.alignment = openpyxl.styles.Alignment(horizontal="center")
            else:
                # Handle complex data types (lists, dicts) by converting to string
                if isinstance(value, (list, dict)):
                    if isinstance(value, list):
                        # If it's a list of dicts with name/amount, format nicely
                        if value and isinstance(value[0], dict) and 'name' in value[0]:
                            formatted_text = ', '.join([f"{item['name']}: ₹{item['amount']}" for item in value])
                            cell.value = formatted_text
                        else:
                            cell.value = str(value) if value else ""
                    else:
                        cell.value = str(value) if value else ""
                elif value is None:
                    cell.value = ""
                else:
                    # Ensure we only set simple data types
                    try:
                        cell.value = value
                    except Exception:
                        cell.value = str(value)
                # Text alignment for non-numeric data
                cell.alignment = openpyxl.styles.Alignment(horizontal="left")
                
    # Add totals row if data contains numeric columns
    if clean_data:
        totals_row_idx = len(clean_data) + 5 + 1  # After data rows + empty row
        
        # Add "Total" label in first column
        total_label_cell = worksheet.cell(row=totals_row_idx, column=1)
        total_label_cell.value = "एकूण फी:"
        total_label_cell.font = openpyxl.styles.Font(bold=True, size=10)
        total_label_cell.fill = openpyxl.styles.PatternFill(start_color="F0F0F0", end_color="F0F0F0", fill_type="solid")
        
        # Calculate totals for numeric columns
        for col_idx, col_name in enumerate(df.columns, start=1):
            # Check if column contains numeric data (fee amounts)
            is_numeric_column = False
            
            # Check if any row has numeric data for this column
            for row in clean_data:
                value = row.get(col_name, 0)
                if isinstance(value, (int, float)) and value > 0:
                    is_numeric_column = True
                    break
                elif isinstance(value, str) and value.startswith('₹'):
                    # Parse currency values
                    try:
                        numeric_value = float(value.replace('₹', '').replace(',', ''))
                        if numeric_value > 0:
                            is_numeric_column = True
                            break
                    except:
                        pass
            
            # Also include columns with specific keywords
            if any(keyword in col_name for keyword in ['फी', 'एकूण', 'रक्कम', 'Total']) or is_numeric_column:
                # Calculate sum for this column
                column_total = 0
                for row in clean_data:
                    value = row.get(col_name, 0)
                    if isinstance(value, (int, float)):
                        column_total += value
                    elif isinstance(value, str) and value.startswith('₹'):
                        # Parse currency values
                        try:
                            numeric_value = float(value.replace('₹', '').replace(',', ''))
                            column_total += numeric_value
                        except:
                            pass
                
                # Add total cell with proper formatting
                total_cell = worksheet.cell(row=totals_row_idx, column=col_idx)
                if column_total > 0:
                    total_cell.value = column_total
                    total_cell.number_format = '₹#,##0.00'
                else:
                    total_cell.value = 0  # Show 0 for zero totals instead of blank
                    total_cell.number_format = '₹#,##0.00'
                
                total_cell.font = openpyxl.styles.Font(bold=True, size=10)
                total_cell.fill = openpyxl.styles.PatternFill(start_color="F0F0F0", end_color="F0F0F0", fill_type="solid")
                total_cell.border = openpyxl.styles.Border(
                    left=openpyxl.styles.Side(style='thin'),
                    right=openpyxl.styles.Side(style='thin'),
                    top=openpyxl.styles.Side(style='thin'),
                    bottom=openpyxl.styles.Side(style='thin')
                )
    
    # Set optimized column widths for A4 size (reduced for better fit)
    column_widths = {
        'पावती क्र.': 10,
        'प्रवेश क्र.': 10,
        'विद्यार्थाचे नाव': 16,
        'वर्ग': 5,
        'तुकडी': 6,
        'दिनांक': 10,
        'पेमेंट मोड': 8,
        'एकूण रक्कम': 10
    }
    
    # Determine total columns for dynamic width adjustment
    total_cols = len(df.columns)
    
    for col_idx, col_name in enumerate(df.columns, start=1):
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        # Use predefined width if available, otherwise calculate
        if col_name in column_widths:
            worksheet.column_dimensions[col_letter].width = column_widths[col_name]
        elif 'फी' in col_name or 'शुल्क' in col_name:
            # Fee columns get smaller width for A4 fit - adjust based on total columns
            if total_cols > 10:
                worksheet.column_dimensions[col_letter].width = 8
            elif total_cols > 8:
                worksheet.column_dimensions[col_letter].width = 10
            else:
                worksheet.column_dimensions[col_letter].width = 12
        else:
            # Default width for other columns (smaller for A4)
            max_length = max([len(str(clean_data[i].get(col_name, ''))) for i in range(len(clean_data))] + [len(col_name)])
            if total_cols > 10:
                worksheet.column_dimensions[col_letter].width = min(max_length + 1, 10)
            else:
                worksheet.column_dimensions[col_letter].width = min(max_length + 2, 14)
    
    # Set page setup for A4 and landscape orientation
    worksheet.page_setup.orientation = worksheet.ORIENTATION_LANDSCAPE
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A4
    worksheet.page_margins.left = 0.5
    worksheet.page_margins.right = 0.5
    worksheet.page_margins.top = 0.75
    worksheet.page_margins.bottom = 0.75
    
    # Auto-fit print area
    worksheet.page_setup.fitToWidth = 1
    worksheet.page_setup.fitToHeight = 0
    
    # Save workbook to BytesIO
    workbook.save(output)
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

# Helper function to get date range text for report headers
def get_date_range_text(start_date, end_date):
    if start_date and end_date:
        start = datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        end = datetime.strptime(end_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        return f"दिनांक: {start} ते {end}"
    elif start_date:
        start = datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        return f"दिनांक: {start} पासून"
    elif end_date:
        end = datetime.strptime(end_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        return f"दिनांक: {end} पर्यंत"
    else:
        return "सर्व दिनांक"

# Function to get collections report data (for PDF and Excel)
def get_collections_report_data(params):
    # Build query with user information
    query = db.session.query(
        Receipt.receipt_number,
        Receipt.payment_date,
        Receipt.total_amount,
        Receipt.payment_mode,
        Student.name.label('student_name'),
        Student.admission_number,
        Student.standard,
        Student.division,
        User.table_name.label('collected_by')
    ).join(Student).outerjoin(User, Receipt.created_by_user_id == User.id)
    
    # Apply filters
    if 'start_date' in params and params['start_date']:
        query = query.filter(Receipt.payment_date >= datetime.strptime(params['start_date'], '%Y-%m-%d'))
    if 'end_date' in params and params['end_date']:
        query = query.filter(Receipt.payment_date <= datetime.strptime(params['end_date'], '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get results
    receipts = query.order_by(Receipt.payment_date.desc()).all()
    
    # Prepare data for response
    result = []
    for receipt in receipts:
        result.append({
            'पावती क्र.': receipt.receipt_number,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'विद्यार्थाचे नाव': receipt.student_name,
            'प्रवेश क्र.': receipt.admission_number or '',
            'वर्ग': receipt.standard,
            'तुकडी': receipt.division,
            'रक्कम (₹)': f"₹{receipt.total_amount:,.2f}",
            'पद्धत': receipt.payment_mode,
            'संकलनकर्ता': receipt.collected_by or 'अज्ञात'
        })
    
    return result

# Function to get fee types report data (for PDF and Excel)
def get_fee_types_report_data(params):
    # Build query to get summary by fee type
    query = db.session.query(
        FeeType.name,
        FeeType.category,
        db.func.sum(FeePayment.amount).label('total_amount'),
        db.func.count(FeePayment.id).label('num_payments')
    ).join(
        FeeType, FeePayment.fee_type_id == FeeType.id
    ).join(
        Receipt, FeePayment.receipt_id == Receipt.id
    ).group_by(
        FeeType.id
    )
    
    # Apply filters
    if 'start_date' in params and params['start_date']:
        query = query.filter(Receipt.payment_date >= datetime.strptime(params['start_date'], '%Y-%m-%d'))
    if 'end_date' in params and params['end_date']:
        query = query.filter(Receipt.payment_date <= datetime.strptime(params['end_date'], '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get results
    fee_data = query.order_by(FeeType.category).all()
    
    # Prepare data for response
    result = []
    for fee in fee_data:
        result.append({
            'फी प्रकार': fee.name,
            'श्रेणी': fee.category,
            'एकूण रक्कम (₹)': f"₹{fee.total_amount:,.2f}",
            'पावत्या': fee.num_payments
        })
    
    return result

# Function to get class report data with dynamic fee columns (for PDF and Excel)
def get_class_report_data(params):
    # Debug information
    print(f"Searching for class report with params: {params}")
    
    # Extract filters first
    standard_filter = params.get('standard', '').strip()
    division_filter = params.get('division', '').strip().upper()
    
    print(f"Filtering with standard: '{standard_filter}', division: '{division_filter}'")
    
    # Get all students first
    all_students = Student.query.order_by(Student.name).all()
    
    # If specific standard/division filter is applied, make sure to include all students from that class/division
    # even if they haven't paid fees yet (to show complete class roster)
    
    # Filter students based on class and division
    filtered_students = []
    for student in all_students:
        # Apply standard filter
        if standard_filter and student.standard != standard_filter:
            continue
            
        # Apply division filter  
        if division_filter:
            if division_filter == 'A' and student.division not in ['A', 'अ']:
                continue
            elif division_filter == 'B' and student.division not in ['B', 'ब']:
                continue
            elif division_filter == 'C' and student.division not in ['C', 'क']:
                continue
            elif division_filter not in ['A', 'B', 'C'] and student.division != division_filter:
                continue
        
        filtered_students.append(student)
    
    print(f"Found {len(filtered_students)} students after class/division filtering")
    
    # Get all fee types for creating dynamic columns (only नियमित फी category)
    regular_fee_types = FeeType.query.filter_by(category="नियमित फी").order_by(FeeType.name).all()
    print(f"Found {len(regular_fee_types)} regular fee types:")
    for fee_type in regular_fee_types:
        print(f"  - {fee_type.name} (₹{fee_type.amount})")
    
    # Debug: Check if HSC होकेशनल MT fee is included
    hsc_mt_fee = None
    for fee_type in regular_fee_types:
        if 'MT' in fee_type.name:
            hsc_mt_fee = fee_type
            print(f"Found HSC MT fee: {fee_type.name} (ID: {fee_type.id})")
            break
    
    if not hsc_mt_fee:
        print("HSC MT fee not found in regular fee types!")
    
    # Prepare data for response - include ALL students (even those who haven't paid)
    result = []
    for student in filtered_students:
        # Calculate total fees paid for this student
        total_paid = db.session.query(db.func.sum(Receipt.total_amount)).filter_by(student_id=student.id).scalar() or 0
        
        print(f"Student: {student.name}, Total paid: {total_paid}")
        
        # Get latest receipt for this student
        latest_receipt = Receipt.query.filter_by(student_id=student.id).order_by(Receipt.payment_date.desc()).first()
        latest_date = latest_receipt.payment_date.strftime('%d-%m-%Y') if latest_receipt else 'फी भरलेली नाही'
        
        # Get package fees paid by this student
        package_fees_paid = db.session.query(FeeType.name).join(FeePayment).filter(
            FeePayment.student_id == student.id,
            FeeType.category == 'पॅकेज फी'
        ).distinct().all()
        
        package_fee_names = [fee.name for fee in package_fees_paid] if package_fees_paid else []
        package_fee_text = ', '.join(package_fee_names) if package_fee_names else 'कोणताही पॅकेज नाही'
        
        # Calculate total fees paid
        student_total = db.session.query(db.func.sum(Receipt.total_amount)).filter_by(student_id=student.id).scalar() or 0
        
        # Create basic student info with only required columns
        student_data = {
            'प्रवेश क्र.': student.admission_number,
            'विद्यार्थाचे नाव': student.name,
            'वर्ग': student.standard,
            'तुकडी': student.division,
            'शेवटची पावती': latest_date,
            'निवडलेले पॅकेज फी': package_fee_text,
            'एकूण भरलेली फी': f"₹{student_total:,.2f}"
        }
        
        result.append(student_data)
        print(f"Added student: {student.name} with total amount: ₹{student_total}")
    
    print(f"Returning {len(result)} students in final result")
    return result

# Function to get fee category report data (for PDF and Excel)
def get_fee_category_report_data(params, category):
    """Get detailed data for specific fee category (Regular or Package) with individual fee columns"""
    # Get all fee types for this category to create dynamic columns
    fee_types = FeeType.query.filter_by(category=category).order_by(FeeType.name).all()
    
    # Get all receipts for the specified category with user info and payment reference
    query = db.session.query(
        Receipt.id,
        Receipt.receipt_number,
        Receipt.payment_date,
        Receipt.payment_mode,
        Receipt.payment_reference,
        Receipt.total_amount,
        Student.name,
        Student.standard,
        Student.division,
        Student.admission_number,
        User.table_name.label('collected_by')
    ).join(Student).outerjoin(User, Receipt.created_by_user_id == User.id).filter(Receipt.fee_category == category)
    
    # Apply filters
    if 'start_date' in params and params['start_date']:
        query = query.filter(Receipt.payment_date >= datetime.strptime(params['start_date'], '%Y-%m-%d'))
    if 'end_date' in params and params['end_date']:
        query = query.filter(Receipt.payment_date <= datetime.strptime(params['end_date'], '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get receipts
    receipts = query.order_by(Receipt.payment_date.desc()).all()
    
    # First pass: identify which fee types have any payments in this data set
    fee_types_with_payments = set()
    for receipt in receipts:
        for fee_type in fee_types:
            fee_amount = db.session.query(db.func.sum(FeePayment.amount)).filter_by(
                receipt_id=receipt.id,
                fee_type_id=fee_type.id
            ).scalar() or 0
            if fee_amount > 0:
                fee_types_with_payments.add(fee_type.name)
    
    # Filter fee types to only those with payments
    active_fee_types = [ft for ft in fee_types if ft.name in fee_types_with_payments]
    print(f"Active {category} fee types with payments: {[ft.name for ft in active_fee_types]}")
    
    # Prepare data with individual fee type columns (only active ones)
    result = []
    for receipt in receipts:
        # Build basic receipt data
        receipt_data = {
            'पावती क्र.': receipt.receipt_number,
            'प्रवेश क्र.': receipt.admission_number or '',
            'विद्यार्थाचे नाव': receipt.name,
            'वर्ग': receipt.standard,
            'तुकडी': receipt.division,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'पेमेंट मोड': receipt.payment_mode,
            'UTR NO': receipt.payment_reference or '',
            'संकलनकर्ता': receipt.collected_by or 'अज्ञात'
        }
        
        # Add individual fee type columns (only for active fee types)
        total_fees = 0
        for fee_type in active_fee_types:
            # Get amount paid for this specific fee type in this receipt
            fee_amount = db.session.query(db.func.sum(FeePayment.amount)).filter_by(
                receipt_id=receipt.id,
                fee_type_id=fee_type.id
            ).scalar() or 0
            
            receipt_data[fee_type.name] = fee_amount
            total_fees += fee_amount
        
        # Add total column
        receipt_data['एकूण रक्कम'] = total_fees
        
        result.append(receipt_data)
    
    return result



@app.route('/api/school/update', methods=['POST'])
@login_required
def api_update_school_info():
    """Update school information in config"""
    try:
        # Get form data
        school_name = request.form.get('schoolName', '')
        school_address = request.form.get('schoolAddress', '')
        school_contact = request.form.get('schoolContact', '')
        school_established = request.form.get('schoolEstablished', '')
        school_website = request.form.get('schoolWebsite', '')
        school_email = request.form.get('schoolEmail', '')
        
        # Handle logo upload if present
        logo_filename = None
        if 'schoolLogo' in request.files:
            logo_file = request.files['schoolLogo']
            
            # Only process if a file was actually selected
            if logo_file and logo_file.filename:
                # Check if the file has an allowed extension
                allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
                if '.' in logo_file.filename:
                    file_ext = logo_file.filename.rsplit('.', 1)[1].lower()
                    if file_ext in allowed_extensions:
                        # Generate a secure filename
                        import time
                        logo_filename = f"school_logo_{int(time.time())}.{file_ext}"
                        
                        # Save the file
                        upload_folder = app.config.get('UPLOAD_FOLDER', 'static/uploads')
                        if not os.path.exists(upload_folder):
                            os.makedirs(upload_folder)
                        logo_file.save(os.path.join(upload_folder, logo_filename))
                    else:
                        return jsonify({'success': False, 'error': 'अवैध फाइल प्रकार. फक्त PNG, JPG, JPEG, GIF फाइल्स स्वीकारल्या जातात.'}), 400
        
        # Load current settings
        from config import load_school_settings, save_school_settings
        current_settings = load_school_settings()
        
        # Update settings
        updated_settings = {
            'name': school_name,
            'address': school_address,
            'contact': school_contact,
            'established': school_established,
            'website': school_website or current_settings.get('website', 'www.ssmandal.net'),
            'email': school_email or current_settings.get('email', 'hmsagoli@gmail.com,admin@ssmandal.net'),
            'logo': logo_filename if logo_filename else current_settings.get('logo')
        }
        
        # Save updated settings
        save_school_settings(updated_settings)
        
        # Update app config with new values
        app.config['SCHOOL_NAME'] = updated_settings['name']
        app.config['SCHOOL_ADDRESS'] = updated_settings['address']
        app.config['SCHOOL_CONTACT'] = updated_settings['contact']
        app.config['SCHOOL_ESTABLISHED'] = updated_settings['established']
        app.config['SCHOOL_WEBSITE'] = updated_settings['website']
        app.config['SCHOOL_EMAIL'] = updated_settings['email']
        app.config['SCHOOL_LOGO'] = updated_settings['logo']
        
        return jsonify({
            'success': True,
            'message': 'शाळेची माहिती यशस्वीरित्या अपडेट केली आहे.'
        })
        
    except Exception as e:
        print(f"Error updating school info: {str(e)}")
        return jsonify({'success': False, 'error': f'माहिती अपडेट करताना त्रुटी: {str(e)}'}), 500

# Template file download routes
@app.route('/download/new_regular_fee_template')
def download_new_regular_fee_template():
    """Download new format template for regular fee data upload"""
    try:
        import openpyxl
        import io
        
        # Create a new workbook and worksheet
        workbook = openpyxl.Workbook()
        worksheet = workbook.active
        worksheet.title = "Regular Fee Template"
        
        # Add headers
        headers = ['S.No', 'Class', 'Division', 'Student Name', 'Admission Number', 'Roll Number', 'Mobile Number']
        for col_idx, header in enumerate(headers, start=1):
            cell = worksheet.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = openpyxl.styles.Font(bold=True)
            cell.fill = openpyxl.styles.PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
        
        # Add sample data row
        sample_data = [1, '6', 'A', 'Student Name', 'ADM001', 'ROLL001', '9876543210']
        for col_idx, data in enumerate(sample_data, start=1):
            worksheet.cell(row=2, column=col_idx, value=data)
        
        # Set column widths
        column_widths = [8, 10, 10, 25, 18, 15, 15]
        for col_idx, width in enumerate(column_widths, start=1):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            worksheet.column_dimensions[col_letter].width = width
        
        # Save to BytesIO
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name="नवीन_नियमित_फी_टेम्पलेट.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        print(f'Template download error: {str(e)}')
        flash(f'टेम्पलेट डाउनलोड करताना त्रुटी: {str(e)}', 'danger')
        return redirect(url_for('settings'))

@app.route('/download/package_fee_template')
def download_package_fee_template():
    """Download template for package fee data upload"""
    try:
        import openpyxl
        import io
        
        # Create a new workbook and worksheet
        workbook = openpyxl.Workbook()
        worksheet = workbook.active
        worksheet.title = "Package Fee Template"
        
        # Add headers
        headers = ['S.No', 'Class', 'Division', 'Student Name', 'Admission Number', 'Roll Number', 'Mobile Number']
        for col_idx, header in enumerate(headers, start=1):
            cell = worksheet.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = openpyxl.styles.Font(bold=True)
            cell.fill = openpyxl.styles.PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
        
        # Add sample data row
        sample_data = [1, '6', 'A', 'Student Name', 'ADM001', 'ROLL001', '9876543210']
        for col_idx, data in enumerate(sample_data, start=1):
            worksheet.cell(row=2, column=col_idx, value=data)
        
        # Set column widths
        column_widths = [8, 10, 10, 25, 18, 15, 15]
        for col_idx, width in enumerate(column_widths, start=1):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            worksheet.column_dimensions[col_letter].width = width
        
        # Save to BytesIO
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name="पॅकेज_फी_टेम्पलेट.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        print(f'Package template download error: {str(e)}')
        flash(f'पॅकेज फी टेम्पलेट डाउनलोड करताना त्रुटी: {str(e)}', 'danger')
        return redirect(url_for('settings'))

# File upload routes
@app.route('/upload/regular_fee', methods=['POST'])
@login_required
def upload_regular_fee():
    """Upload regular fee data from Excel"""
    print("Regular fee upload function called")
    
    if 'file' not in request.files:
        print("No file in request")
        return jsonify({'success': False, 'error': 'फाईल आढळली नाही'}), 400
    
    file = request.files['file']
    if file.filename == '':
        print("Empty file name")
        return jsonify({'success': False, 'error': 'फाईल निवडली नाही'}), 400
    
    # Check file extension
    if not file.filename.endswith('.xlsx'):
        print(f"Invalid file extension: {file.filename}")
        return jsonify({'success': False, 'error': 'फक्त Excel (.xlsx) फाईल स्वीकारली जाईल'}), 400
    
    try:
        print(f"Processing file: {file.filename}")
        
        # Save file temporarily
        temp_file_path = os.path.join('static', 'uploads', 'temp_upload.xlsx')
        file.save(temp_file_path)
        
        # Load Excel file and check format
        df = pd.read_excel(temp_file_path)
        print(f"Excel loaded, found {len(df)} rows")
        print("Original columns:", df.columns.tolist())
        
        # Check if this is the new format (S.No, Class, Division, Student Name)
        column_names = [str(col).strip() for col in df.columns]
        has_new_format = any('S.No' in col for col in column_names) and any('Student Name' in col for col in column_names)
        
        if has_new_format or len(df.columns) <= 5:
            print("Using simplified upload for 4-5 column format")
            from simple_upload_fix import process_simple_excel_upload
            success, message = process_simple_excel_upload(temp_file_path)
            
            # Clean up temp file
            try:
                os.remove(temp_file_path)
            except:
                pass
                
            if success:
                return jsonify({'success': True, 'message': message})
            else:
                return jsonify({'success': False, 'error': message}), 400
        
        # Load Excel file from saved location for reliability
        df = pd.read_excel(temp_file_path)
        print(f"Excel loaded, found {len(df)} rows")
        
        # Check if 'तुकडी' column exists, if not, add it next to 'वर्ग' column
        print("Original columns:", df.columns.tolist())
        
        has_division_column = False
        for col in df.columns:
            if 'तुकडी' in str(col):
                has_division_column = True
                break
                
        # If no division column, add one after 'वर्ग' column
        if not has_division_column:
            print("No division column found, adding one")
            # Find वर्ग column position
            varg_pos = None
            for i, col in enumerate(df.columns):
                if 'वर्ग' in str(col):
                    varg_pos = i
                    break
                    
            if varg_pos is not None:
                # Create new column list with 'तुकडी' after 'वर्ग'
                new_columns = list(df.columns)
                new_columns.insert(varg_pos + 1, 'तुकडी')
                
                # Create new dataframe with the reorganized columns
                new_df = pd.DataFrame(columns=new_columns)
                
                # Copy data from original df
                for i, row in df.iterrows():
                    new_row = {}
                    for j, col in enumerate(df.columns):
                        # Copy original data
                        if j <= varg_pos:
                            new_row[new_columns[j]] = row[col]
                        else:
                            # Shift columns after वर्ग by 1
                            new_row[new_columns[j+1]] = row[col]
                    
                    # Default empty value for तुकडी
                    new_row['तुकडी'] = ''
                    new_df.loc[len(new_df)] = new_row
                
                df = new_df
                print("Added तुकडी column after वर्ग column")
                
        # Map Marathi column headers to English field names
        column_map = {
            'अ.क्र.': 'id',
            'विद्यार्थाचे नाव': 'name',
            'वर्ग': 'standard',
            'तुकडी': 'division',
            'रोल नंबर': 'roll_number',
            'प्रवेश क्रमांक': 'admission_number'
        }
        
        # Print available columns
        print("Final columns:", df.columns.tolist())
        
        # Rename columns 
        df_renamed = df.rename(columns=column_map)
        
        # Validate required columns
        required_fields = ['name', 'standard', 'roll_number', 'admission_number']
        missing_fields = []
        for field in required_fields:
            if field not in df_renamed.columns:
                missing_fields.append(field)
        
        if False:  # Skip validation
            print(f"Missing required fields: {missing_fields}")
            # Clean up temp file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            return jsonify({'success': False, 'error': f'फाईलमध्ये आवश्यक स्तंभ आढळले नाहीत: {", ".join(missing_fields)}'}), 400
        
        # Import students
        students_added = 0
        for index, row in df_renamed.iterrows():
            try:
                # Handle potential NaN values
                # Use third column for name, fourth for class, fifth for division
                name = str(row.iloc[2]).strip() if len(df.columns) > 2 and not pd.isna(row.iloc[2]) else ""
                standard = str(row.iloc[3]).strip() if len(df.columns) > 3 and not pd.isna(row.iloc[3]) else "10"
                division = str(row.iloc[4]).strip() if len(df.columns) > 4 and not pd.isna(row.iloc[4]) else "अ"
                roll_number = str(index + 1).zfill(3)
                admission_number = f"{standard}{division}-{roll_number}"
                # Skip rows with empty critical fields
                if not name or name == "nan" or len(name) < 2:
                    print(f"Skipping row {index+1} due to missing name or admission number")
                    continue
                
                # Check if student already exists
                existing_student = Student.query.filter_by(admission_number=admission_number).first()
                if not existing_student:
                    # Create new student
                    new_student = Student(
                        name=name,
                        roll_number=roll_number,
                        standard=standard,
                        division=division,
                        admission_number=admission_number
                    )
                    db.session.add(new_student)
                    students_added += 1
                    print(f"Added student: {name}, Class: {standard}, Division: {division}")
            except Exception as row_error:
                print(f"Error processing row {index+1}: {str(row_error)}")
        
        db.session.commit()
        
        # Clean up temp file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        print(f"Successfully added {students_added} students")
        return jsonify({
            'success': True, 
            'message': f'यशस्वीरित्या {students_added} नवीन विद्यार्थी आयात केले.'
        })
    
    except Exception as e:
        db.session.rollback()
        print(f"Excel upload error: {str(e)}")
        # Clean up temp file in case of exception
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return jsonify({'success': False, 'error': f'फाईल प्रक्रिया करताना त्रुटी आली: {str(e)}'}), 500

@app.route('/upload/package_fee', methods=['POST'])
def upload_package_fee():
    """Upload package fee data from Excel"""
    print("Package fee upload function called")
    
    if 'file' not in request.files:
        print("No file in request")
        return jsonify({'success': False, 'error': 'फाईल आढळली नाही'}), 400
    
    file = request.files['file']
    if file.filename == '':
        print("Empty file name")
        return jsonify({'success': False, 'error': 'फाईल निवडली नाही'}), 400
    
    # Check file extension
    if not file.filename.endswith('.xlsx'):
        print(f"Invalid file extension: {file.filename}")
        return jsonify({'success': False, 'error': 'फक्त Excel (.xlsx) फाईल स्वीकारली जाईल'}), 400
    
    try:
        print(f"Processing package fee file: {file.filename}")
        
        # Save file temporarily
        temp_file_path = os.path.join('static', 'uploads', 'temp_upload_package.xlsx')
        file.save(temp_file_path)
        
        # Load Excel file and check format
        df = pd.read_excel(temp_file_path)
        print(f"Excel loaded, found {len(df)} rows")
        print("Original columns:", df.columns.tolist())
        
        # Check if this is the new format (S.No, Class, Division, Student Name)
        column_names = [str(col).strip() for col in df.columns]
        has_new_format = any('S.No' in col for col in column_names) and any('Student Name' in col for col in column_names)
        
        if has_new_format:
            print("Package fee: Detected new format (S.No, Class, Division, Student Name)")
            # Return error message - same students cannot be uploaded for both fee types
            return jsonify({
                'success': False, 
                'error': 'या विद्यार्थ्यांची यादी आधीपासूनच नियमित फी मध्ये upload केली आहे. पॅकेज फी साठी वेगळी विद्यार्थी यादी वापरा.'
            }), 400
        
        # Continue with original Marathi format processing for package fee
        
        # Load Excel file from saved location for reliability
        df = pd.read_excel(temp_file_path)
        print(f"Excel loaded, found {len(df)} rows")
        
        # Check if 'तुकडी' column exists, if not, add it next to 'वर्ग' column
        print("Original columns:", df.columns.tolist())
        
        has_division_column = False
        for col in df.columns:
            if 'तुकडी' in str(col):
                has_division_column = True
                break
                
        # If no division column, add one after 'वर्ग' column
        if not has_division_column:
            print("No division column found, adding one")
            # Find वर्ग column position
            varg_pos = None
            for i, col in enumerate(df.columns):
                if 'वर्ग' in str(col):
                    varg_pos = i
                    break
                    
            if varg_pos is not None:
                # Create new column list with 'तुकडी' after 'वर्ग'
                new_columns = list(df.columns)
                new_columns.insert(varg_pos + 1, 'तुकडी')
                
                # Create new dataframe with the reorganized columns
                new_df = pd.DataFrame(columns=new_columns)
                
                # Copy data from original df
                for i, row in df.iterrows():
                    new_row = {}
                    for j, col in enumerate(df.columns):
                        # Copy original data
                        if j <= varg_pos:
                            new_row[new_columns[j]] = row[col]
                        else:
                            # Shift columns after वर्ग by 1
                            new_row[new_columns[j+1]] = row[col]
                    
                    # Default empty value for तुकडी
                    new_row['तुकडी'] = ''
                    new_df.loc[len(new_df)] = new_row
                
                df = new_df
                print("Added तुकडी column after वर्ग column")
                
        # Map Marathi column headers to English field names
        column_map = {
            'अ.क्र.': 'id',
            'विद्यार्थाचे नाव': 'name',
            'वर्ग': 'standard',
            'तुकडी': 'division',
            'रोल नंबर': 'roll_number',
            'प्रवेश क्रमांक': 'admission_number'
        }
        
        # Print available columns
        print("Final columns:", df.columns.tolist())
        
        # Rename columns 
        df_renamed = df.rename(columns=column_map)
        
        # Validate required columns
        required_fields = ['name', 'standard', 'roll_number', 'admission_number']
        missing_fields = []
        for field in required_fields:
            if field not in df_renamed.columns:
                missing_fields.append(field)
        
        if False:  # Skip validation
            print(f"Missing required fields: {missing_fields}")
            # Clean up temp file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            return jsonify({'success': False, 'error': f'फाईलमध्ये आवश्यक स्तंभ आढळले नाहीत: {", ".join(missing_fields)}'}), 400
        
        # Import students
        students_added = 0
        for index, row in df_renamed.iterrows():
            try:
                # Handle potential NaN values
                name = str(row['name']) if not pd.isna(row['name']) else ""
                roll_number = str(row['roll_number']) if not pd.isna(row['roll_number']) else ""
                standard = str(row['standard']) if not pd.isna(row['standard']) else ""
                division = str(row.get('division', '')) if not pd.isna(row.get('division', '')) else ""
                admission_number = str(row['admission_number']) if not pd.isna(row['admission_number']) else ""
                
                # Skip rows with empty critical fields
                if not name or not admission_number:
                    print(f"Skipping row {index+1} due to missing name or admission number")
                    continue
                
                # Check if student already exists
                existing_student = Student.query.filter_by(admission_number=admission_number).first()
                if not existing_student:
                    # Create new student
                    new_student = Student(
                        name=name,
                        roll_number=roll_number,
                        standard=standard,
                        division=division,
                        admission_number=admission_number
                    )
                    db.session.add(new_student)
                    students_added += 1
                    print(f"Added student: {name}, Class: {standard}, Division: {division}")
            except Exception as row_error:
                print(f"Error processing row {index+1}: {str(row_error)}")
        
        db.session.commit()
        
        # Clean up temp file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        print(f"Successfully added {students_added} students")
        return jsonify({
            'success': True, 
            'message': f'यशस्वीरित्या {students_added} नवीन विद्यार्थी आयात केले.'
        })
    
    except Exception as e:
        db.session.rollback()
        print(f"Excel upload error: {str(e)}")
        # Clean up temp file in case of exception
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return jsonify({'success': False, 'error': f'फाईल प्रक्रिया करताना त्रुटी आली: {str(e)}'}), 500

def create_default_data():
    """Create default users, fee types, and sample students"""
    try:
        # Check if users already exist
        existing_users = User.query.count()
        if existing_users == 0:
            # Create 4 default users
            users_data = [
                {"username": "admin", "table_name": "Admin", "password": "admin123"},
                {"username": "table1", "table_name": "Table1", "password": "123"},
                {"username": "table2", "table_name": "Table2", "password": "123"},
                {"username": "table3", "table_name": "Table3", "password": "123"}
            ]
            
            for user_data in users_data:
                user = User(
                    username=user_data["username"],
                    table_name=user_data["table_name"]
                )
                user.set_password(user_data["password"])
                # Set admin flag for admin user
                if user_data["username"] == "admin":
                    user.is_admin = True
                db.session.add(user)
            
            print("4 default users created successfully")
        
        # Check if fee types already exist
        existing_fee_types = FeeType.query.count()
        if existing_fee_types == 0:
            # Create default fee types
            fee_types_data = [
                {"name": "शाळा शुल्क", "amount": 500.0, "category": "नियमित फी"},
                {"name": "पुस्तक शुल्क", "amount": 300.0, "category": "नियमित फी"},
                {"name": "खेळ शुल्क", "amount": 200.0, "category": "नियमित फी"},
                {"name": "वार्षिक पॅकेज", "amount": 1500.0, "category": "पॅकेज फी"},
                {"name": "परीक्षा फी पॅकेज", "amount": 800.0, "category": "पॅकेज फी"}
            ]
            
            for fee_data in fee_types_data:
                fee_type = FeeType(
                    name=fee_data["name"],
                    amount=fee_data["amount"],
                    category=fee_data["category"]
                )
                db.session.add(fee_type)
            
            print("Default fee types created successfully")
        
        # Check if students already exist
        existing_students = Student.query.count()
        if existing_students == 0:
            # Create sample students
            students_data = [
                {"name": "राज शर्मा", "roll_number": "001", "standard": "10", "division": "अ", "admission_number": "10अ-001"},
                {"name": "सुनीता पाटील", "roll_number": "002", "standard": "10", "division": "अ", "admission_number": "10अ-002"},
                {"name": "विकास जाधव", "roll_number": "003", "standard": "9", "division": "ब", "admission_number": "9ब-003"},
                {"name": "प्रिया देशमुख", "roll_number": "004", "standard": "9", "division": "ब", "admission_number": "9ब-004"},
                {"name": "अमित कुलकर्णी", "roll_number": "005", "standard": "8", "division": "अ", "admission_number": "8अ-005"}
            ]
            
            for student_data in students_data:
                student = Student(
                    name=student_data["name"],
                    roll_number=student_data["roll_number"],
                    standard=student_data["standard"],
                    division=student_data["division"],
                    admission_number=student_data["admission_number"]
                )
                db.session.add(student)
            
            print("Sample students created successfully")
        
        # Check if classes already exist in master table
        from models import ClassMaster, DivisionMaster
        existing_classes = ClassMaster.query.count()
        if existing_classes == 0:
            # Create default classes
            default_classes = ["8", "9", "10", "11", "12"]
            for class_name in default_classes:
                class_entry = ClassMaster(name=class_name)
                db.session.add(class_entry)
            print("Default classes created successfully")
        
        # Check if divisions already exist in master table
        existing_divisions = DivisionMaster.query.count()
        if existing_divisions == 0:
            # Create default divisions
            default_divisions = ["अ", "ब", "क", "ड"]
            for division_name in default_divisions:
                division_entry = DivisionMaster(name=division_name)
                db.session.add(division_entry)
            print("Default divisions created successfully")
        
        db.session.commit()
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating default data: {str(e)}")

@app.route('/get_classes')
def get_classes():
    """Get all classes from class master table"""
    try:
        from models import ClassMaster
        classes = ClassMaster.query.all()
        class_list = [cls.name for cls in classes]
        return jsonify({'success': True, 'classes': sorted(class_list)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_divisions')
def get_divisions():
    """Get all divisions from division master table"""
    try:
        from models import DivisionMaster
        divisions = DivisionMaster.query.all()
        division_list = [div.name for div in divisions]
        return jsonify({'success': True, 'divisions': sorted(division_list)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/add_class', methods=['POST'])
@login_required
def add_class():
    """Add a new class option"""
    try:
        from models import ClassMaster
        data = request.get_json()
        class_name = data.get('class_name', '').strip()
        
        if not class_name:
            return jsonify({'success': False, 'message': 'वर्गाचे नाव आवश्यक आहे'})
        
        # Check if class already exists
        existing = ClassMaster.query.filter_by(name=class_name).first()
        if existing:
            return jsonify({'success': False, 'message': 'हा वर्ग आधीपासूनच अस्तित्वात आहे'})
        
        # Add new class to master table
        new_class = ClassMaster(name=class_name)
        
        db.session.add(new_class)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'वर्ग यशस्वीरित्या जोडला गेला'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/remove_class', methods=['POST'])
@login_required
def remove_class():
    """Remove a class from master table and all its students"""
    try:
        from models import ClassMaster
        data = request.get_json()
        class_name = data.get('class_name', '').strip()
        
        if not class_name:
            return jsonify({'success': False, 'message': 'वर्गाचे नाव आवश्यक आहे'})
        
        # Delete from master table
        class_to_delete = ClassMaster.query.filter_by(name=class_name).first()
        if class_to_delete:
            db.session.delete(class_to_delete)
        
        # Delete all students in this class
        students = db.session.query(Student).filter_by(standard=class_name).all()
        for student in students:
            # Delete related fee payments and receipts
            db.session.query(FeePayment).filter_by(student_id=student.id).delete()
            receipts = db.session.query(Receipt).filter_by(student_id=student.id).all()
            for receipt in receipts:
                db.session.delete(receipt)
            db.session.delete(student)
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'वर्ग आणि त्यातील सर्व विद्यार्थी काढले गेले'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/add_division', methods=['POST'])
@login_required
def add_division():
    """Add a new division option"""
    try:
        from models import DivisionMaster
        data = request.get_json()
        division_name = data.get('division_name', '').strip()
        
        if not division_name:
            return jsonify({'success': False, 'message': 'तुकडीचे नाव आवश्यक आहे'})
        
        # Check if division already exists
        existing = DivisionMaster.query.filter_by(name=division_name).first()
        if existing:
            return jsonify({'success': False, 'message': 'ही तुकडी आधीपासूनच अस्तित्वात आहे'})
        
        # Add new division to master table
        new_division = DivisionMaster(name=division_name)
        
        db.session.add(new_division)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'तुकडी यशस्वीरित्या जोडली गेली'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/remove_division', methods=['POST'])
@login_required
def remove_division():
    """Remove a division from master table and all its students"""
    try:
        from models import DivisionMaster
        data = request.get_json()
        division_name = data.get('division_name', '').strip()
        
        if not division_name:
            return jsonify({'success': False, 'message': 'तुकडीचे नाव आवश्यक आहे'})
        
        # Delete from master table
        division_to_delete = DivisionMaster.query.filter_by(name=division_name).first()
        if division_to_delete:
            db.session.delete(division_to_delete)
        
        # Delete all students in this division
        students = db.session.query(Student).filter_by(division=division_name).all()
        for student in students:
            # Delete related fee payments and receipts
            db.session.query(FeePayment).filter_by(student_id=student.id).delete()
            receipts = db.session.query(Receipt).filter_by(student_id=student.id).all()
            for receipt in receipts:
                db.session.delete(receipt)
            db.session.delete(student)
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'तुकडी आणि त्यातील सर्व विद्यार्थी काढले गेले'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

def get_online_payments_report_data(params):
    """Get detailed data for online payments only - for bank statement reconciliation"""
    
    # Define online payment modes
    online_payment_modes = ['ऑनलाइन', 'नेट बँकिंग', 'डेबिट कार्ड', 'क्रेडिट कार्ड', 'UPI', 'RTGS', 'NEFT', 'IMPS']
    
    # Base query - only receipts with online payment modes, include fee details and user info
    query = db.session.query(
        Receipt.receipt_number,
        Receipt.payment_date,
        Receipt.total_amount,
        Receipt.payment_mode,
        Receipt.payment_reference,
        Student.name.label('student_name'),
        Student.admission_number,
        Student.standard,
        Student.division,
        Receipt.fee_category,
        Receipt.id.label('receipt_id'),
        User.table_name.label('collected_by')
    ).join(Student, Receipt.student_id == Student.id).outerjoin(User, Receipt.created_by_user_id == User.id).filter(
        Receipt.payment_mode.in_(online_payment_modes)
    )
    
    # Apply date filters
    if 'start_date' in params:
        query = query.filter(Receipt.payment_date >= datetime.strptime(params['start_date'], '%Y-%m-%d'))
    if 'end_date' in params:
        query = query.filter(Receipt.payment_date <= datetime.strptime(params['end_date'], '%Y-%m-%d') + pd.Timedelta(days=1))
    
    # Get receipts ordered by date (ascending for serial numbering)
    receipts = query.order_by(Receipt.payment_date.asc()).all()
    
    # Prepare data for response with serial numbering and individual fee columns
    result = []
    all_fee_amounts = {}  # Track all fee types with non-zero amounts
    
    # Generate serial numbers based on chronological order of online payments
    for index, receipt in enumerate(receipts, 1):
        # Get detailed fee payments for this receipt
        fee_payments = db.session.query(
            FeePayment.amount,
            FeeType.name.label('fee_name')
        ).join(FeeType, FeePayment.fee_type_id == FeeType.id).filter(
            FeePayment.receipt_id == receipt.receipt_id
        ).all()
        
        # Create a dictionary for fee amounts
        fee_amounts = {}
        for payment in fee_payments:
            fee_amounts[payment.fee_name] = payment.amount
            # Track fee types that have amounts > 0
            if payment.amount > 0:
                all_fee_amounts[payment.fee_name] = True
        
        # Base receipt data
        receipt_data = {
            'ऑनलाइन पेमेंट क्र.': f"{index:04d}",  # Serial number like 0001, 0002, etc.
            'पावती क्र.': receipt.receipt_number,
            'प्रवेश क्र.': receipt.admission_number or '',
            'विद्यार्थाचे नाव': receipt.student_name,
            'वर्ग': receipt.standard,
            'तुकडी': receipt.division,
            'दिनांक': receipt.payment_date.strftime('%d-%m-%Y'),
            'पेमेंट मोड': receipt.payment_mode,
            'रेफरन्स नंबर': receipt.payment_reference or '',
            'फी प्रकार': receipt.fee_category,
            'संकलनकर्ता': receipt.collected_by or 'अज्ञात'
        }
        
        # Add individual fee type columns (only for fees with amounts > 0)
        for fee_type_name in fee_amounts.keys():
            if fee_amounts[fee_type_name] > 0:
                receipt_data[fee_type_name] = fee_amounts[fee_type_name]
        
        # Add total amount at the end
        receipt_data['एकूण रक्कम'] = receipt.total_amount
        
        result.append(receipt_data)
    
    print(f"Returning online payments report data with {len(result)} receipts")
    return result

@app.route('/api/get-classes-for-reports')
@login_required
def get_classes_for_reports():
    """Get all classes for reports dropdown"""
    try:
        from models import ClassMaster
        classes = ClassMaster.query.order_by(ClassMaster.name).all()
        class_list = [cls.name for cls in classes]
        print(f"Returning classes for reports: {class_list}")
        return jsonify(class_list)
    except Exception as e:
        print(f"Error getting classes for reports: {e}")
        return jsonify([])

@app.route('/api/get-divisions-for-reports')
@login_required
def get_divisions_for_reports():
    """Get all divisions for reports dropdown"""
    try:
        from models import DivisionMaster
        divisions = DivisionMaster.query.order_by(DivisionMaster.name).all()
        division_list = [div.name for div in divisions]
        print(f"Returning divisions for reports: {division_list}")
        return jsonify(division_list)
    except Exception as e:
        print(f"Error getting divisions for reports: {e}")
        return jsonify([])

# Demand Management Routes
@app.route('/demand-management')
@login_required
def demand_management():
    """Demand management page with detailed information - department specific filtering"""
    try:
        from models import DemandRequest
        
        # Check if we have user context for department filtering
        current_user_dept = getattr(current_user, 'table_name', None) or getattr(current_user, 'username', 'admin')
        
        # For fee system users (admin, table1, table2, table3), show all demands by default
        # For organization users, filter by department
        if hasattr(current_user, 'department'):
            user_dept = current_user.department
            
            # Filter demands based on user department
            if user_dept == 'SANTHA':
                # SANTHA users see all demands (Purchase Committee view)
                demands = DemandRequest.query.order_by(DemandRequest.created_at.desc()).all()
                show_stats = True
            else:
                # Other department users see only their department's demands
                demands = DemandRequest.query.filter_by(department=user_dept).order_by(DemandRequest.created_at.desc()).all()
                show_stats = False  # Don't show aggregate stats for department-specific view
        else:
            # Fee system users see all demands
            demands = DemandRequest.query.order_by(DemandRequest.created_at.desc()).all()
            show_stats = True
            user_dept = 'admin'
        
        # Calculate statistics only for SANTHA or admin users
        stats = None
        if show_stats:
            stats = {
                'pending': DemandRequest.query.filter_by(status='pending').count(),
                'approved': DemandRequest.query.filter_by(status='approved').count(),
                'total_amount': db.session.query(db.func.sum(DemandRequest.estimated_amount)).filter_by(status='approved').scalar() or 0,
                'departments': DemandRequest.query.with_entities(DemandRequest.department).distinct().count()
            }
        
        # Enhanced demands with additional details for display
        enhanced_demands = []
        for demand in demands:
            enhanced_demand = {
                'id': demand.id,
                'विभागाचे_नाव': demand.department_name if hasattr(demand, 'department_name') else demand.department,
                'department_code': demand.department,
                'वस्तूचे_नाव': demand.item_name,
                'किमत': f"₹{demand.estimated_amount:,.2f}",
                'कशासाठी_लागणार_आहे': demand.description,
                'वस्तू_वापर_माहिती': f"{demand.item_name} - {demand.description}",
                'quotation_filename': getattr(demand, 'quotation_filename', None),
                'status': demand.status,
                'priority': demand.priority,
                'requested_by': demand.requested_by,
                'created_at': demand.created_at.strftime('%d-%m-%Y %H:%M'),
                'contractor_name': getattr(demand, 'contractor_details', ''),
                'required_date': demand.required_date.strftime('%d-%m-%Y') if hasattr(demand, 'required_date') and demand.required_date else ''
            }
            enhanced_demands.append(enhanced_demand)
        
        return render_template('demand_management.html', 
                             demands=enhanced_demands, 
                             stats=stats,
                             user_department=user_dept if 'user_dept' in locals() else 'admin')
        
    except Exception as e:
        print(f"Error in demand management: {e}")
        return render_template('demand_management.html', demands=[], stats={'pending': 0, 'approved': 0, 'total_amount': 0, 'departments': 0})

@app.route('/api/add-demand', methods=['POST'])
@login_required  
def add_demand():
    """Add new demand request"""
    try:
        from models import DemandRequest, DemandAttachment
        import os
        from werkzeug.utils import secure_filename
        
        # Get form data
        item_name = request.form.get('item_name')
        department = request.form.get('department')
        estimated_amount = float(request.form.get('estimated_amount', 0))
        description = request.form.get('description', '')
        priority = request.form.get('priority', 'medium')
        contractor_details = request.form.get('contractor_details', '')
        required_date = request.form.get('required_date')
        requested_by = request.form.get('requested_by', 'अज्ञात')
        
        # Validate required fields
        if not item_name or not department or not estimated_amount:
            return jsonify({'success': False, 'message': 'सर्व आवश्यक फील्ड भरावेत'})
        
        # Create demand request
        demand = DemandRequest(
            item_name=item_name,
            department=department,
            estimated_amount=estimated_amount,
            description=description,
            priority=priority,
            contractor_details=contractor_details,
            requested_by=requested_by
        )
        
        # Parse required date
        if required_date:
            try:
                demand.required_date = datetime.strptime(required_date, '%Y-%m-%d').date()
            except:
                pass
        
        db.session.add(demand)
        db.session.flush()  # To get the ID
        
        # Handle file uploads
        uploaded_files = request.files.getlist('attachments')
        if uploaded_files:
            # Ensure upload directory exists
            upload_dir = os.path.join('static', 'demand_attachments')
            os.makedirs(upload_dir, exist_ok=True)
            
            for file in uploaded_files:
                if file and file.filename:
                    filename = secure_filename(file.filename)
                    # Add timestamp to prevent naming conflicts
                    filename = f"{int(datetime.now().timestamp())}_{filename}"
                    file_path = os.path.join(upload_dir, filename)
                    file.save(file_path)
                    
                    # Create attachment record
                    attachment = DemandAttachment(
                        demand_id=demand.id,
                        filename=file.filename,
                        file_path=f'/static/demand_attachments/{filename}',
                        file_type=file.content_type or 'unknown'
                    )
                    db.session.add(attachment)
        
        db.session.commit()
        return jsonify({'success': True, 'message': 'मागणी यशस्वीरित्या जोडली गेली'})
        
    except Exception as e:
        db.session.rollback()
        print(f"Error adding demand: {e}")
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/api/delete-demand/<int:demand_id>', methods=['DELETE'])
@login_required
def delete_demand(demand_id):
    """Delete demand request"""
    try:
        from models import DemandRequest
        
        demand = DemandRequest.query.get_or_404(demand_id)
        
        # Only allow deletion of pending demands
        if demand.status != 'pending':
            return jsonify({'success': False, 'message': 'केवळ प्रलंबित मागणी काढल्या जाऊ शकतात'})
        
        # Delete associated files
        for attachment in demand.attachments:
            try:
                file_path = attachment.file_path.replace('/static/', 'static/')
                if os.path.exists(file_path):
                    os.remove(file_path)
            except:
                pass
        
        db.session.delete(demand)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'मागणी काढली गेली'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/demand/<int:demand_id>')
@login_required
def view_demand(demand_id):
    """View demand details"""
    try:
        from models import DemandRequest
        demand = DemandRequest.query.get_or_404(demand_id)
        return render_template('demand_detail.html', demand=demand)
    except Exception as e:
        print(f"Error viewing demand: {e}")
        return "Demand not found", 404

# PURCHASE MANAGEMENT ROUTES
@app.route('/purchase-management')
def purchase_management():
    """Purchase management dashboard"""
    try:
        from models import PurchaseOrder, PurchaseBill
        
        # Get statistics
        total_orders = PurchaseOrder.query.count()
        pending_orders = PurchaseOrder.query.filter_by(status='pending').count()
        pending_bills = PurchaseBill.query.filter_by(payment_status='pending').count()
        
        # Get recent orders
        recent_orders = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).limit(10).all()
        
        return render_template('purchase_management.html',
                             total_orders=total_orders,
                             pending_orders=pending_orders,
                             pending_bills=pending_bills,
                             recent_orders=recent_orders)
    except Exception as e:
        print(f"Purchase management error: {e}")
        # Create default template with basic stats
        return render_template('purchase_management.html',
                             total_orders=0,
                             pending_orders=0,
                             pending_bills=0,
                             recent_orders=[])

@app.route('/api/purchase-orders', methods=['GET'])
def get_purchase_orders():
    """Get all purchase orders with filtering"""
    from models import PurchaseOrder
    
    # Get filter parameters
    department = request.args.get('department', '')
    status = request.args.get('status', '')
    
    query = PurchaseOrder.query
    
    if department:
        query = query.filter_by(department=department)
    if status:
        query = query.filter_by(status=status)
    
    orders = query.order_by(PurchaseOrder.created_at.desc()).all()
    
    return jsonify([{
        'id': order.id,
        'po_number': order.po_number,
        'supplier_name': order.supplier_name,
        'department': order.department,
        'department_name': order.department_name,
        'total_amount': order.final_amount,
        'status': order.status,
        'order_date': order.order_date.strftime('%d/%m/%Y'),
        'ordered_by': order.ordered_by
    } for order in orders])

@app.route('/api/purchase-orders/add', methods=['POST'])
def add_purchase_order():
    """Add new purchase order"""
    try:
        from models import PurchaseOrder, PurchaseItem
        data = request.json
        
        # Create purchase order
        po = PurchaseOrder()
        po.po_number = po.generate_po_number()
        po.supplier_name = data['supplier_name']
        po.supplier_contact = data.get('supplier_contact', '')
        po.supplier_address = data.get('supplier_address', '')
        po.supplier_gst = data.get('supplier_gst', '')
        po.department = data['department']
        po.expected_delivery = datetime.strptime(data['expected_delivery'], '%Y-%m-%d').date() if data.get('expected_delivery') else None
        po.ordered_by = current_user.username
        po.notes = data.get('notes', '')
        
        db.session.add(po)
        db.session.flush()  # Get PO ID
        
        # Add items
        total_amount = 0
        for item_data in data['items']:
            item = PurchaseItem()
            item.purchase_order_id = po.id
            item.item_name = item_data['item_name']
            item.description = item_data.get('description', '')
            item.quantity = int(item_data['quantity'])
            item.unit = item_data.get('unit', 'नग')
            item.rate_per_unit = float(item_data['rate_per_unit'])
            item.total_amount = item.quantity * item.rate_per_unit
            item.pending_quantity = item.quantity
            
            total_amount += item.total_amount
            db.session.add(item)
        
        # Calculate final amounts
        po.total_amount = total_amount
        po.tax_amount = total_amount * 0.18  # 18% GST
        po.final_amount = total_amount + po.tax_amount
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'खरेदी ऑर्डर {po.po_number} यशस्वीपणे तयार केला',
            'po_number': po.po_number
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/api/purchase-orders/<int:po_id>/delete', methods=['DELETE'])
def delete_purchase_order(po_id):
    """Delete purchase order"""
    try:
        from models import PurchaseOrder
        po = PurchaseOrder.query.get_or_404(po_id)
        
        db.session.delete(po)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'खरेदी ऑर्डर डिलीट केला'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'त्रुटी: {str(e)}'})

@app.route('/purchase-order/<int:po_id>')
def view_purchase_order(po_id):
    """View purchase order details"""
    from models import PurchaseOrder
    po = PurchaseOrder.query.get_or_404(po_id)
    return render_template('purchase_order_detail.html', purchase_order=po)

# Stock Management API Routes for Main System
@app.route('/api/upload-stock-excel', methods=['POST'])
def upload_stock_excel():
    """Upload department stock items from Excel file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'फाइल निवडली नाही'})
        
        file = request.files['file']
        department = request.form.get('department', '')
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'फाइल निवडली नाही'})
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = os.path.join('uploads', filename)
        file.save(filepath)
        
        # Read Excel file
        try:
            df = pd.read_excel(filepath)
        except Exception as e:
            os.remove(filepath)  # Clean up
            return jsonify({'success': False, 'error': f'Excel file read करता आली नाही: {str(e)}'})
        
        # Process and save stock items
        uploaded_count = 0
        
        for index, row in df.iterrows():
            try:
                # Create new stock item
                stock_item = StockItem(
                    department=department,
                    item_name=str(row.get('वस्तूचे नाव', '')).strip(),
                    category=str(row.get('श्रेणी', '')).strip() if pd.notna(row.get('श्रेणी')) else None,
                    quantity=int(row.get('संख्या', 0)) if pd.notna(row.get('संख्या')) else 0,
                    unit=str(row.get('एकक', '')).strip() if pd.notna(row.get('एकक')) else None,
                    rate_per_unit=float(row.get('दराची प्रति एकक', 0)) if pd.notna(row.get('दराची प्रति एकक')) else 0.0,
                    total_value=float(row.get('एकूण मूल्य', 0)) if pd.notna(row.get('एकूण मूल्य')) else 0.0,
                    supplier_name=str(row.get('पुरवठादाराचे नाव', '')).strip() if pd.notna(row.get('पुरवठादाराचे नाव')) else None,
                    condition_status=str(row.get('स्थिती', '')).strip() if pd.notna(row.get('स्थिती')) else None,
                    location=str(row.get('स्थान', '')).strip() if pd.notna(row.get('स्थान')) else None,
                    remarks=str(row.get('टिप्पणी', '')).strip() if pd.notna(row.get('टिप्पणी')) else None,
                    uploaded_by=department,
                    uploaded_at=datetime.now()
                )
                
                # Skip empty rows
                if stock_item.item_name and stock_item.item_name.strip():
                    db.session.add(stock_item)
                    uploaded_count += 1
                    
            except Exception as e:
                print(f"Error processing row {index}: {str(e)}")
                continue
        
        # Update department stock status
        dept_status = DepartmentStockStatus.query.filter_by(department=department).first()
        if not dept_status:
            dept_status = DepartmentStockStatus(department=department)
        
        dept_status.has_uploaded_stock = True
        dept_status.last_upload_date = datetime.now()
        dept_status.upload_count += uploaded_count
        dept_status.status_updated_by = department
        dept_status.status_updated_at = datetime.now()
        
        db.session.add(dept_status)
        
        # Commit to database
        try:
            db.session.commit()
            os.remove(filepath)  # Clean up uploaded file
            return jsonify({'success': True, 'uploaded_count': uploaded_count})
        except Exception as e:
            db.session.rollback()
            os.remove(filepath)  # Clean up
            return jsonify({'success': False, 'error': f'Database मध्ये save करता आले नाही: {str(e)}'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Upload error: {str(e)}'})

@app.route('/api/download-stock-template')
def download_stock_template():
    """Download Excel template for stock upload"""
    try:
        import pandas as pd
        
        # Create template with Marathi headers
        template_data = {
            'वस्तूचे नाव': ['उदा. कॉम्प्युटर', 'उदा. टेबल', 'उदा. खुर्ची'],
            'श्रेणी': ['इलेक्ट्रॉनिक्स', 'फर्निचर', 'फर्निचर'],
            'संख्या': [1, 5, 10],
            'एकक': ['पीस', 'पीस', 'पीस'],
            'दराची प्रति एकक': [50000, 3000, 1500],
            'एकूण मूल्य': [50000, 15000, 15000],
            'खरेदी दिनांक': ['2024-01-15', '2024-02-10', '2024-03-05'],
            'पुरवठादाराचे नाव': ['ABC Computers', 'XYZ Furniture', 'XYZ Furniture'],
            'स्थिती': ['चांगली', 'चांगली', 'मध्यम'],
            'स्थान': ['कार्यालय', 'वर्गखोली', 'वर्गखोली'],
            'टिप्पणी': ['नवीन खरेदी', 'नूतनीकरण', 'जुने']
        }
        
        df = pd.DataFrame(template_data)
        
        # Create Excel file in memory
        from io import BytesIO
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Stock Template', index=False)
        
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        response.headers['Content-Disposition'] = 'attachment; filename=Stock_Upload_Template.xlsx'
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'Template create करता आले नाही: {str(e)}'})

@app.route('/api/get-stock-counts')
def get_stock_counts():
    """Get stock item counts and status for all departments"""
    try:
        counts = {}
        status_info = {}
        departments = ['SCSHS', 'SCSSV', 'JBS', 'MES']
        
        for dept in departments:
            count = StockItem.query.filter_by(department=dept).count()
            counts[dept] = count
            
            # Get department status
            dept_status = DepartmentStockStatus.query.filter_by(department=dept).first()
            if dept_status:
                status_info[dept] = {
                    'has_uploaded': dept_status.has_uploaded_stock,
                    'last_upload': dept_status.last_upload_date.strftime('%d-%m-%Y') if dept_status.last_upload_date else None,
                    'upload_count': dept_status.upload_count,
                    'reason': dept_status.not_uploaded_reason
                }
            else:
                status_info[dept] = {
                    'has_uploaded': False,
                    'last_upload': None,
                    'upload_count': 0,
                    'reason': 'साहित्य यादी अद्याप upload केली नाही'
                }
        
        return jsonify({'success': True, 'counts': counts, 'status': status_info})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/all-stock-view')
def all_stock_view():
    """SANTHA central stock view - all departments combined"""
    try:
        all_stock = StockItem.query.order_by(StockItem.department, StockItem.item_name).all()
        
        # Group by department
        stock_by_dept = {}
        for item in all_stock:
            if item.department not in stock_by_dept:
                stock_by_dept[item.department] = []
            stock_by_dept[item.department].append(item)
        
        return render_template('all_stock_view.html', stock_by_dept=stock_by_dept)
        
    except Exception as e:
        return render_template('error.html', error=f'Stock view error: {str(e)}')

@app.route('/api/export-all-stock-excel')
def export_all_stock_excel():
    """Export all department stock to Excel"""
    try:
        import pandas as pd
        from io import BytesIO
        
        all_stock = StockItem.query.order_by(StockItem.department, StockItem.item_name).all()
        
        # Prepare data for Excel
        stock_data = []
        for item in all_stock:
            stock_data.append({
                'विभाग': item.department,
                'वस्तूचे नाव': item.item_name,
                'श्रेणी': item.category or 'N/A',
                'संख्या': item.quantity,
                'एकक': item.unit or 'N/A',
                'दराची प्रति एकक': item.rate_per_unit,
                'एकूण मूल्य': item.total_value,
                'पुरवठादाराचे नाव': item.supplier_name or 'N/A',
                'स्थिती': item.condition_status or 'N/A',
                'स्थान': item.location or 'N/A',
                'टिप्पणी': item.remarks or 'N/A',
                'Upload केली': item.uploaded_by or 'N/A',
                'Upload दिनांक': item.uploaded_at.strftime('%d-%m-%Y') if item.uploaded_at else 'N/A'
            })
        
        df = pd.DataFrame(stock_data)
        
        # Create Excel file in memory
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='All Stock', index=False)
        
        output.seek(0)
        
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        response.headers['Content-Disposition'] = 'attachment; filename=All_Departments_Stock.xlsx'
        
        return response
        
    except Exception as e:
        return jsonify({'error': f'Excel export error: {str(e)}'})

@app.route('/api/update-department-stock-reason', methods=['POST'])
def update_department_stock_reason():
    """Update reason why department hasn't uploaded stock"""
    try:
        data = request.get_json()
        department = data.get('department')
        reason = data.get('reason')
        
        if not department or not reason:
            return jsonify({'success': False, 'error': 'Department and reason required'})
        
        dept_status = DepartmentStockStatus.query.filter_by(department=department).first()
        if not dept_status:
            dept_status = DepartmentStockStatus(department=department)
        
        dept_status.not_uploaded_reason = reason
        dept_status.status_updated_by = 'SANTHA'
        dept_status.status_updated_at = datetime.now()
        
        db.session.add(dept_status)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'कारण अपडेट केले'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/update-demand-tracking', methods=['POST'])
def update_demand_tracking():
    """Update demand tracking details"""
    try:
        data = request.get_json()
        demand_id = data.get('demand_id')
        
        demand = DemandRequest.query.get_or_404(demand_id)
        
        # Update purchase decision
        if 'purchase_decision' in data:
            demand.purchase_decision = data['purchase_decision']
            
        # Update rejection reason
        if 'rejection_reason' in data:
            demand.rejection_reason = data['rejection_reason']
            
        # Update approval details
        if 'approval_date' in data and data['approval_date']:
            from datetime import datetime
            demand.approval_date = datetime.strptime(data['approval_date'], '%Y-%m-%d').date()
        if 'approved_by' in data:
            demand.approved_by = data['approved_by']
            
        # Update supplier details
        if 'selected_supplier' in data:
            demand.selected_supplier = data['selected_supplier']
        if 'supplier_contact' in data:
            demand.supplier_contact = data['supplier_contact']
        if 'quoted_amount' in data and data['quoted_amount']:
            demand.quoted_amount = float(data['quoted_amount'])
            
        # Update delivery details
        if 'expected_delivery_date' in data and data['expected_delivery_date']:
            from datetime import datetime
            demand.expected_delivery_date = datetime.strptime(data['expected_delivery_date'], '%Y-%m-%d').date()
        if 'delivery_status' in data:
            demand.delivery_status = data['delivery_status']
            
        # Update tracking notes
        if 'tracking_notes' in data:
            demand.tracking_notes = data['tracking_notes']
            
        # Update PO number
        if 'po_number' in data:
            demand.po_number = data['po_number']
        
        demand.updated_at = datetime.now()
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'मागणी तपशील अपडेट केले'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/demand/<int:demand_id>/details')
def get_demand_details(demand_id):
    """Get detailed demand information for tracking"""
    try:
        demand = DemandRequest.query.get_or_404(demand_id)
        
        demand_data = {
            'id': demand.id,
            'item_name': demand.item_name,
            'वस्तूचे_नाव': demand.item_name,
            'department_name': demand.department_name,
            'विभागाचे_नाव': demand.department_name,
            'estimated_amount': demand.estimated_amount,
            'purchase_decision': demand.purchase_decision,
            'rejection_reason': demand.rejection_reason,
            'approval_date': demand.approval_date.strftime('%Y-%m-%d') if demand.approval_date else '',
            'approved_by': demand.approved_by,
            'selected_supplier': demand.selected_supplier,
            'supplier_contact': demand.supplier_contact,
            'quoted_amount': demand.quoted_amount,
            'expected_delivery_date': demand.expected_delivery_date.strftime('%Y-%m-%d') if demand.expected_delivery_date else '',
            'delivery_status': demand.delivery_status,
            'po_number': demand.po_number,
            'tracking_notes': demand.tracking_notes
        }
        
        return jsonify({'success': True, 'demand': demand_data})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# UTKARSH Business Management Routes
@app.route('/utkarsh-direct')
def utkarsh_direct():
    """Direct access to UTKARSH business management dashboard"""
    try:
        # Get basic statistics
        total_products = UtkarshProduction.query.count()
        total_sales = UtkarshSale.query.count()
        total_canteen_bills = UtkarshCanteenBill.query.count()
        total_customers = UtkarshCustomer.query.count()
        
        # Get recent production data
        recent_productions = UtkarshProduction.query.order_by(UtkarshProduction.created_at.desc()).limit(5).all()
        
        # Get recent canteen bills
        recent_bills = UtkarshCanteenBill.query.order_by(UtkarshCanteenBill.created_at.desc()).limit(5).all()
        
        # Get recent sales
        recent_sales = UtkarshSale.query.join(UtkarshCustomer).order_by(UtkarshSale.created_at.desc()).limit(5).all()
        
        # Calculate totals
        total_production_cost = db.session.query(db.func.sum(UtkarshProduction.total_cost)).scalar() or 0
        total_sales_amount = db.session.query(db.func.sum(UtkarshSale.total_amount)).scalar() or 0
        total_canteen_amount = db.session.query(db.func.sum(UtkarshCanteenBill.total_amount)).scalar() or 0
        
        return render_template('utkarsh_dashboard.html',
                               total_products=total_products,
                               total_sales=total_sales,
                               total_canteen_bills=total_canteen_bills,
                               total_customers=total_customers,
                               recent_productions=recent_productions,
                               recent_bills=recent_bills,
                               recent_sales=recent_sales,
                               total_production_cost=total_production_cost,
                               total_sales_amount=total_sales_amount,
                               total_canteen_amount=total_canteen_amount)
                               
    except Exception as e:
        print(f"Error in utkarsh dashboard: {e}")
        return render_template('utkarsh_dashboard.html',
                               total_products=0,
                               total_sales=0,
                               total_canteen_bills=0,
                               total_customers=0,
                               recent_productions=[],
                               recent_bills=[],
                               recent_sales=[],
                               total_production_cost=0,
                               total_sales_amount=0,
                               total_canteen_amount=0)

# Create tables and default data in a background thread so importing app.py
# (fee app) never blocks gunicorn worker boot / deployment healthchecks.
def _fee_app_db_setup():
    try:
        with app.app_context():
            db.create_all()
            create_default_data()
        print("✅ Fee app DB setup complete (background)")
    except Exception as _e:
        print(f"⚠️ Fee app DB setup failed: {_e}")

import threading as _fee_boot_threading
_fee_boot_threading.Thread(target=_fee_app_db_setup, daemon=True).start()
