# Copy exact online version with all latest updates
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import pandas as pd
import openpyxl
import tempfile

app = Flask(__name__)
app.secret_key = "sanskruti_samvardhan_mandal_secret_offline_v9"

# Offline SQLite Database Configuration
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'instance', 'organization_offline_v9.db')
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATABASE_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# File upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create necessary folders
for folder in ['uploads', 'temp_uploads', 'instance']:
    if not os.path.exists(folder):
        os.makedirs(folder)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

db = SQLAlchemy(app)

# Login Manager Setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    # Demo users for offline system
    demo_users = {
        'admin': {'department': 'ADMIN', 'full_name': 'व्यवस्थापक', 'role': 'admin'},
        'scshs_user': {'department': 'SCSHS', 'full_name': 'हायस्कूल संयोजक', 'role': 'user'},
        'scssv_user': {'department': 'SCSSV', 'full_name': 'सैनिक विद्यालय संयोजक', 'role': 'user'},
        'jbs_user': {'department': 'JBS', 'full_name': 'ज्युनियर स्कूल संयोजक', 'role': 'user'},
        'santha_user': {'department': 'SANTHA', 'full_name': 'सांस्कृतिक संयोजक', 'role': 'user'},
        'mes_user': {'department': 'MES', 'full_name': 'मिलेनियम स्कूल संयोजक', 'role': 'user'}
    }
    
    if user_id in demo_users:
        from flask_login import UserMixin
        class TempUser(UserMixin):
            def __init__(self, username, data):
                self.id = username
                self.username = username
                self.department = data['department']
                self.full_name = data['full_name']
                self.role = data['role']
            
            @property
            def is_active(self):
                return True
        
        return TempUser(user_id, demo_users[user_id])
    return None

# Database Models
class OrganizationUser(UserMixin, db.Model):
    __tablename__ = 'organization_users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(50), default='user')
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(15))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    marathi_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    head_name = db.Column(db.String(100))
    contact_number = db.Column(db.String(15))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    established_year = db.Column(db.Integer)
    color = db.Column(db.String(10), default='#FF6B35')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Announcement(db.Model):
    __tablename__ = 'announcements'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    department_code = db.Column(db.String(20), db.ForeignKey('departments.code'), nullable=False)
    priority = db.Column(db.String(20), default='normal')
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('organization_users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)

class Event(db.Model):
    __tablename__ = 'events'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    department_code = db.Column(db.String(20), db.ForeignKey('departments.code'), nullable=False)
    event_date = db.Column(db.DateTime, nullable=False)
    venue = db.Column(db.String(200))
    organizer = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('organization_users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DemandRequest(db.Model):
    __tablename__ = 'demand_requests'
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(50), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    estimated_cost = db.Column(db.Float, nullable=False)
    item_usage_info = db.Column(db.Text)
    status = db.Column(db.String(50), default='प्रलंबित')
    priority = db.Column(db.String(50), default='मध्यम')
    requested_by = db.Column(db.String(100), nullable=False)
    request_date = db.Column(db.DateTime, default=datetime.utcnow)
    contractor_name = db.Column(db.String(200))
    required_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_by = db.Column(db.String(100))
    approved_at = db.Column(db.DateTime)

class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'
    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(50), unique=True, nullable=False)
    department = db.Column(db.String(50), nullable=False)
    supplier_name = db.Column(db.String(200), nullable=False)
    supplier_contact = db.Column(db.String(15))
    supplier_address = db.Column(db.Text)
    item_details = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    gst_amount = db.Column(db.Float, default=0.0)
    final_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='प्रलंबित')
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    delivery_date = db.Column(db.DateTime)
    remarks = db.Column(db.Text)
    created_by = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class StockItem(db.Model):
    __tablename__ = 'stock_items'
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(50), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=0)
    unit = db.Column(db.String(50))
    rate_per_unit = db.Column(db.Float, default=0.0)
    total_value = db.Column(db.Float, default=0.0)
    supplier_name = db.Column(db.String(200))
    condition_status = db.Column(db.String(100))
    location = db.Column(db.String(200))
    remarks = db.Column(db.Text)
    uploaded_by = db.Column(db.String(100))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

# Import all routes from online system
@app.route('/')
def index():
    departments = [
        {'code': 'SCSHS', 'marathi_name': 'श्री छत्रपति शिवाजी हायस्कूल', 'color': '#28a745'},
        {'code': 'SCSSV', 'marathi_name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'color': '#007bff'},
        {'code': 'JBS', 'marathi_name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'color': '#ffc107'},
        {'code': 'SANTHA', 'marathi_name': 'संस्कृती संवर्धन मंडळ - संथा', 'color': '#FF6B35'},
        {'code': 'MES', 'marathi_name': 'मिलिनियम स्कूल', 'color': '#dc3545'}
    ]
    return render_template('org_index.html', departments=departments)

@app.route('/department/<department_code>')
def department_detail(department_code):
    departments = {
        'SCSHS': {'code': 'SCSHS', 'name': 'श्री छत्रपति शिवाजी हायस्कूल', 'marathi_name': 'श्री छत्रपति शिवाजी हायस्कूल', 'color': '#28a745'},
        'SCSSV': {'code': 'SCSSV', 'name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'marathi_name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'color': '#007bff'},
        'JBS': {'code': 'JBS', 'name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'marathi_name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'color': '#ffc107'},
        'SANTHA': {'code': 'SANTHA', 'name': 'संस्कृती संवर्धन मंडळ - संथा', 'marathi_name': 'संस्कृती संवर्धन मंडळ - संथा', 'color': '#FF6B35'},
        'MES': {'code': 'MES', 'name': 'मिलिनियम स्कूल', 'marathi_name': 'मिलिनियम स्कूल', 'color': '#dc3545'}
    }
    
    if department_code not in departments:
        flash('विभाग सापडला नाही!', 'danger')
        return redirect(url_for('index'))
    
    department = departments[department_code]
    return render_template('simple_org_dashboard.html', department=department)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        demo_credentials = {
            'admin': 'admin123',
            'scshs': 'scshs123',
            'scssv': 'scssv123', 
            'jbs': 'jbs123',
            'santha': 'santha123',
            'mes': 'mes123'
        }
        
        if username in demo_credentials and password == demo_credentials[username]:
            user_data = {
                'admin': {'department': 'ADMIN', 'full_name': 'व्यवस्थापक', 'role': 'admin'},
                'scshs': {'department': 'SCSHS', 'full_name': 'हायस्कूल संयोजक', 'role': 'user'},
                'scssv': {'department': 'SCSSV', 'full_name': 'सैनिक विद्यालय संयोजक', 'role': 'user'},
                'jbs': {'department': 'JBS', 'full_name': 'ज्युनियर स्कूल संयोजक', 'role': 'user'},
                'santha': {'department': 'SANTHA', 'full_name': 'सांस्कृतिक संयोजक', 'role': 'user'},
                'mes': {'department': 'MES', 'full_name': 'मिलेनियम स्कूल संयोजक', 'role': 'user'}
            }
            
            class TempUser(UserMixin):
                def __init__(self, username, data):
                    self.id = username
                    self.username = username
                    self.department = data['department']
                    self.full_name = data['full_name']
                    self.role = data['role']
                
                @property
                def is_active(self):
                    return True
            
            user = TempUser(username, user_data[username])
            login_user(user)
            
            next_url = request.args.get('next')
            if next_url:
                return redirect(next_url)
            
            if user.department == 'ADMIN':
                return redirect(url_for('admin_panel'))
            else:
                return redirect(url_for('department_detail', department_code=user.department))
        
        flash('चुकीचे username किंवा password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('यशस्वीरित्या logout झाले!', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return redirect(url_for('department_detail', department_code=current_user.department))

@app.route('/admin')
@login_required
def admin_panel():
    if current_user.department != 'ADMIN':
        flash('Admin access आवश्यक आहे!', 'danger')
        return redirect(url_for('dashboard'))
    return render_template('admin_panel.html')

# Stock Management API Routes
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
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'फक्त Excel files (.xlsx, .xls) upload करा'})
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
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
    """Get stock item counts for all departments"""
    try:
        counts = {}
        departments = ['SCSHS', 'SCSSV', 'JBS', 'MES']
        
        for dept in departments:
            count = StockItem.query.filter_by(department=dept).count()
            counts[dept] = count
        
        return jsonify({'success': True, 'counts': counts})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/view-department-stock')
def view_department_stock():
    """View stock items for a specific department"""
    try:
        dept = request.args.get('dept', '')
        
        stock_items = StockItem.query.filter_by(department=dept).order_by(StockItem.uploaded_at.desc()).all()
        
        # Convert to list for display
        stock_list = []
        for item in stock_items:
            stock_list.append({
                'id': item.id,
                'वस्तूचे नाव': item.item_name,
                'श्रेणी': item.category or '',
                'संख्या': item.quantity,
                'एकक': item.unit or '',
                'दराची प्रति एकक': item.rate_per_unit,
                'एकूण मूल्य': item.total_value,
                'पुरवठादार': item.supplier_name or '',
                'स्थिती': item.condition_status or '',
                'स्थान': item.location or '',
                'टिप्पणी': item.remarks or '',
                'Upload दिनांक': item.uploaded_at.strftime('%d-%m-%Y %H:%M') if item.uploaded_at else ''
            })
        
        return render_template('stock_view.html', 
                             stock_items=stock_list, 
                             department=dept,
                             total_items=len(stock_list))
        
    except Exception as e:
        return f"Error: {str(e)}"

def create_default_data():
    """Create default departments and demo data"""
    departments_data = [
        {'code': 'SCSHS', 'name': 'श्री छत्रपति शिवाजी हायस्कूल', 'marathi_name': 'श्री छत्रपति शिवाजी हायस्कूल', 'color': '#28a745'},
        {'code': 'SCSSV', 'name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'marathi_name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'color': '#007bff'},
        {'code': 'JBS', 'name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'marathi_name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'color': '#ffc107'},
        {'code': 'SANTHA', 'name': 'संस्कृती संवर्धन मंडळ - संथा', 'marathi_name': 'संस्कृती संवर्धन मंडळ - संथा', 'color': '#FF6B35'},
        {'code': 'MES', 'name': 'मिलिनियम स्कूल', 'marathi_name': 'मिलिनियम स्कूल', 'color': '#dc3545'},
        {'code': 'ADMIN', 'name': 'प्रशासन विभाग', 'marathi_name': 'प्रशासन विभाग', 'color': '#6c757d'}
    ]
    
    for dept_data in departments_data:
        if not Department.query.filter_by(code=dept_data['code']).first():
            dept = Department(**dept_data)
            db.session.add(dept)
    
    db.session.commit()

if __name__ == '__main__':
    try:
        # Ensure instance directory exists
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        
        print("संस्कृती संवर्धन मंडळ - Starting Offline System v9...")
        print("=" * 50)
        
        with app.app_context():
            print("Creating database tables...")
            db.create_all()
            print("Setting up default data...")
            create_default_data()
            print("✅ Database setup completed!")
        
        print("\n🚀 System started successfully!")
        print("📍 Access URL: http://localhost:5000")
        print("\n🔐 Demo Login Credentials:")
        print("   admin / admin123    (Full Admin Access)")
        print("   scshs / scshs123    (SCSHS School)")
        print("   scssv / scssv123    (SCSSV School)")
        print("   jbs / jbs123        (JBS School)")
        print("   santha / santha123  (Purchase Committee)")
        print("   mes / mes123        (MES School)")
        print("\n📊 Features Available:")
        print("   ✓ Stock Record Excel Upload")
        print("   ✓ Demand Management")
        print("   ✓ Purchase Management")
        print("   ✓ Student Management")
        print("   ✓ SMS Sheet Generation")
        print("   ✓ Complete Department Management")
        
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
        
        print("\n" + "=" * 50)
        print("Server running... Press Ctrl+C to stop")
        
        # Use reloader=False to prevent auto-restart issues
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