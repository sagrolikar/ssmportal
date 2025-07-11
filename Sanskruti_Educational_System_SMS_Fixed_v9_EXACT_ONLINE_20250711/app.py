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
from werkzeug.utils import secure_filename
from datetime import datetime
from flask import make_response
import tempfile
import shutil
from io import BytesIO

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create Flask application
app = Flask(__name__)

# Offline Configuration
app.secret_key = "sanskruti_samvardhan_mandal_offline_exact_copy"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'instance', 'exact_online_copy.db')
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATABASE_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Create necessary directories
for folder in ['instance', 'uploads', 'temp_uploads', 'static/uploads']:
    folder_path = os.path.join(BASE_DIR, folder)
    os.makedirs(folder_path, exist_ok=True)

# Initialize database
db.init_app(app)

# Import exact models from online system
from models import Student, FeeType, FeePayment, Receipt, User, PurchaseOrder, PurchaseItem, PurchaseBill, StockItem, OrganizationUser, Department, Announcement, Event, DemandRequest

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
        total_collected = get_total_collected()
        target = 1000000
        percent = (total_collected / target) * 100
        return min(round(percent, 1), 100)
    except:
        return 0

def get_monthly_collections():
    """Get collections by month for the current year"""
    try:
        from sqlalchemy import extract
        current_year = datetime.now().year
        monthly_data = [0] * 12
        
        collections = db.session.query(
            extract('month', Receipt.payment_date).label('month'),
            db.func.sum(Receipt.total_amount).label('amount')
        ).filter(
            extract('year', Receipt.payment_date) == current_year
        ).group_by(
            extract('month', Receipt.payment_date)
        ).all()
        
        for month, amount in collections:
            monthly_data[int(month) - 1] = float(amount)
        
        return monthly_data
    except:
        return [0] * 12

def get_fee_type_distribution():
    """Get fee distribution by category"""
    try:
        distributions = db.session.query(
            FeeType.category,
            db.func.sum(FeePayment.amount).label('total')
        ).join(FeePayment).group_by(FeeType.category).all()
        
        return {category: float(total) for category, total in distributions}
    except:
        return {}

# Routes - Exact copy from online system
@app.route('/')
def index():
    return render_template('organization_index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Demo credentials for offline system
        demo_credentials = {
            'admin': 'admin123',
            'scshs': 'scshs123',
            'scssv': 'scssv123',
            'jbs': 'jbs123',
            'mes': 'mes123',
            'santha': 'santha123'
        }
        
        if username in demo_credentials and password == demo_credentials[username]:
            session['user_id'] = username
            session['department'] = username.upper() if username != 'admin' else 'ADMIN'
            session['role'] = 'admin' if username == 'admin' else 'user'
            
            if username == 'admin':
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('department_detail', department_code=username.upper()))
        else:
            flash('Invalid credentials')
    
    return render_template('organization_login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('dashboard.html',
                         total_collected=get_total_collected(),
                         total_payments=get_total_payments(),
                         total_students=get_total_students(),
                         target_percent=calculate_target_percent(),
                         monthly_collections=get_monthly_collections(),
                         fee_distribution=get_fee_type_distribution())

@app.route('/department/<department_code>')
def department_detail(department_code):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Department information
    dept_info = {
        'SCSHS': {'name': 'श्री छत्रपती शिवाजी हायस्कूल', 'color': '#28a745'},
        'SCSSV': {'name': 'श्री छत्रपती शाहू सैनिक विद्यालय', 'color': '#007bff'},
        'JBS': {'name': 'श्री छत्रपती शिवाजी जुनियर बेसिक स्कूल', 'color': '#ffc107'},
        'SANTHA': {'name': 'संस्कृती संवर्धन मंडळ - संथा', 'color': '#fd7e14'},
        'MES': {'name': 'मिलेनियम स्कूल', 'color': '#dc3545'}
    }
    
    department = dept_info.get(department_code, {'name': department_code, 'color': '#6c757d'})
    
    return render_template('simple_org_dashboard.html',
                         department_code=department_code,
                         department=department,
                         user_department=session.get('department'))

# Fee Management Routes
@app.route('/fee-management')
@app.route('/fee')
def fee_management():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('fee_dashboard_integrated.html')

@app.route('/fee-login', methods=['GET', 'POST'])
def fee_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Fee system credentials
        fee_credentials = {
            'admin': 'admin123',
            'table1': 'table1123',
            'table2': 'table2123',
            'table3': 'table3123'
        }
        
        if username in fee_credentials and password == fee_credentials[username]:
            session['fee_user'] = username
            session['fee_role'] = 'admin' if username == 'admin' else 'user'
            return redirect(url_for('fee_dashboard'))
        else:
            flash('Invalid credentials')
    
    return render_template('fee_login_integrated.html')

@app.route('/fee-dashboard')
def fee_dashboard():
    if 'fee_user' not in session:
        return redirect(url_for('fee_login'))
    
    return render_template('fee_dashboard_integrated.html',
                         current_user=session.get('fee_user'),
                         total_collected=get_total_collected(),
                         total_payments=get_total_payments(),
                         total_students=get_total_students())

@app.route('/fee-collection')
def fee_collection():
    if 'fee_user' not in session:
        return redirect(url_for('fee_login'))
    
    return render_template('fee_collection.html')

@app.route('/fee-students')
def fee_students():
    if 'fee_user' not in session:
        return redirect(url_for('fee_login'))
    
    students = Student.query.all()
    return render_template('fee_students.html', students=students)

@app.route('/fee-reports')
def fee_reports():
    if 'fee_user' not in session:
        return redirect(url_for('fee_login'))
    
    return render_template('fee_reports.html')

@app.route('/fee-settings')
def fee_settings():
    if 'fee_user' not in session or session.get('fee_role') != 'admin':
        return redirect(url_for('fee_login'))
    
    return render_template('settings.html')

# Student Management Routes
@app.route('/student-management')
def student_management():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    students = Student.query.all()
    return render_template('student_management.html', students=students)

@app.route('/student-upload')
def student_upload():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('student_upload.html')

@app.route('/marks-entry')
def marks_entry():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('marks_entry.html')

# Demand Management Routes
@app.route('/demand-management')
def demand_management():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    demands = DemandRequest.query.all()
    return render_template('demand_management.html', demands=demands)

@app.route('/add-demand', methods=['POST'])
def add_demand():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    try:
        demand = DemandRequest(
            department=request.form.get('department'),
            item_name=request.form.get('item_name'),
            estimated_cost=float(request.form.get('estimated_cost')),
            item_usage_info=request.form.get('item_usage_info'),
            requested_by=request.form.get('requested_by'),
            contractor_name=request.form.get('contractor_name'),
            priority=request.form.get('priority', 'मध्यम')
        )
        
        db.session.add(demand)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Demand added successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Purchase Management Routes
@app.route('/purchase-management')
def purchase_management():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Only SANTHA can access purchase management
    if session.get('department') != 'SANTHA' and session.get('user_id') != 'admin':
        flash('You do not have permission to access purchase management')
        return redirect(url_for('dashboard'))
    
    purchase_orders = PurchaseOrder.query.all()
    return render_template('purchase_management.html', purchase_orders=purchase_orders)

# Stock Management Routes
@app.route('/stock-upload', methods=['GET', 'POST'])
def stock_upload():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)
        
        if file and file.filename.endswith(('.xlsx', '.xls')):
            try:
                # Read Excel file
                df = pd.read_excel(file)
                
                # Process stock data
                for _, row in df.iterrows():
                    stock_item = StockItem(
                        department=session.get('department'),
                        item_name=row.get('वस्तूचे नाव', ''),
                        category=row.get('श्रेणी', ''),
                        quantity=int(row.get('संख्या', 0)),
                        unit=row.get('एकक', ''),
                        rate_per_unit=float(row.get('दराची प्रति एकक', 0)),
                        total_value=float(row.get('एकूण मूल्य', 0)),
                        supplier_name=row.get('पुरवठादाराचे नाव', ''),
                        condition_status=row.get('स्थिती', ''),
                        location=row.get('स्थान', ''),
                        remarks=row.get('टिप्पणी', ''),
                        uploaded_by=session.get('user_id')
                    )
                    db.session.add(stock_item)
                
                db.session.commit()
                flash('Stock data uploaded successfully')
                
            except Exception as e:
                flash(f'Error uploading file: {str(e)}')
    
    return render_template('student_upload.html')

@app.route('/stock-view')
def stock_view():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    department = session.get('department')
    if department == 'SANTHA' or session.get('user_id') == 'admin':
        # Show all stock items for SANTHA/admin
        stock_items = StockItem.query.all()
    else:
        # Show only department-specific stock items
        stock_items = StockItem.query.filter_by(department=department).all()
    
    return render_template('stock_view.html', stock_items=stock_items)

def create_default_data():
    """Create default data for offline system"""
    try:
        # Create default users
        if not User.query.first():
            admin_user = User(
                username='admin',
                password='admin123',
                role='admin',
                department='ADMIN'
            )
            db.session.add(admin_user)
        
        # Create default fee types
        if not FeeType.query.first():
            fee_types = [
                FeeType(name='शिक्षण शुल्क', amount=500, category='Regular'),
                FeeType(name='विकास शुल्क', amount=200, category='Regular'),
                FeeType(name='गणवेश शुल्क', amount=300, category='Package'),
                FeeType(name='पुस्तक शुल्क', amount=400, category='Package')
            ]
            for fee_type in fee_types:
                db.session.add(fee_type)
        
        # Create default departments
        if not Department.query.first():
            departments = [
                Department(code='SCSHS', name='श्री छत्रपती शिवाजी हायस्कूल', marathi_name='श्री छत्रपती शिवाजी हायस्कूल'),
                Department(code='SCSSV', name='श्री छत्रपती शाहू सैनिक विद्यालय', marathi_name='श्री छत्रपती शाहू सैनिक विद्यालय'),
                Department(code='JBS', name='श्री छत्रपती शिवाजी जुनियर बेसिक स्कूल', marathi_name='श्री छत्रपती शिवाजी जुनियर बेसिक स्कूल'),
                Department(code='SANTHA', name='संस्कृती संवर्धन मंडळ - संथा', marathi_name='संस्कृती संवर्धन मंडळ - संथा'),
                Department(code='MES', name='मिलेनियम स्कूल', marathi_name='मिलेनियम स्कूल')
            ]
            for dept in departments:
                db.session.add(dept)
        
        db.session.commit()
        
    except Exception as e:
        print(f"Error creating default data: {e}")
        db.session.rollback()

if __name__ == '__main__':
    try:
        # Ensure instance directory exists
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        
        print("संस्कृती संवर्धन मंडळ - Starting Exact Online Copy v9...")
        print("=" * 60)
        
        with app.app_context():
            print("Creating database tables...")
            db.create_all()
            print("Setting up default data...")
            create_default_data()
            print("✅ Database setup completed!")
        
        print("\n🚀 System started successfully!")
        print("📍 Access URL: http://localhost:5000")
        print("\n🔐 Login Credentials:")
        print("   admin / admin123    (Full Admin Access)")
        print("   scshs / scshs123    (SCSHS School)")
        print("   scssv / scssv123    (SCSSV School)")
        print("   jbs / jbs123        (JBS School)")
        print("   santha / santha123  (Purchase Committee)")
        print("   mes / mes123        (MES School)")
        print("\n📊 Features Available:")
        print("   ✓ Complete Fee Management System")
        print("   ✓ Student Management with Excel Upload")
        print("   ✓ Marks Entry & SMS Sheet Generation")
        print("   ✓ Stock Record Management")
        print("   ✓ Demand & Purchase Management")
        print("   ✓ Department-wise Access Control")
        
        # Auto-open browser
        import webbrowser
        import threading
        
        def open_browser():
            import time
            time.sleep(2)
            try:
                webbrowser.open('http://localhost:5000')
                print("\n🌐 Browser opened automatically!")
            except:
                print("\n⚠️  Please manually open: http://localhost:5000")
        
        threading.Thread(target=open_browser, daemon=True).start()
        
        print("\n" + "=" * 60)
        print("Server running... Press Ctrl+C to stop")
        
        app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)
        
    except Exception as e:
        print(f"\n❌ Error starting system: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Make sure Python is installed")
        print("2. Run: pip install -r requirements.txt")
        print("3. Check if port 5000 is available")
        input("\nPress Enter to exit...")
        import sys
        sys.exit(1)