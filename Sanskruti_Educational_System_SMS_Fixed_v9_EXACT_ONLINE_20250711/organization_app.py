# Complete organizational system exactly like online
import sys
import os
import webbrowser
import threading
import time
import uuid
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime
from werkzeug.middleware.proxy_fix import ProxyFix

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create Flask application
app = Flask(__name__)

# Configuration for offline system
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'instance', 'organizational_system.db')

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATABASE_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

app.secret_key = "sanskruti_samvardhan_mandal_organizational_system_v9"
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Create necessary directories
for folder in ['instance', 'uploads', 'temp_uploads', 'static/uploads']:
    folder_path = os.path.join(BASE_DIR, folder)
    os.makedirs(folder_path, exist_ok=True)

# Initialize database
db.init_app(app)

# Login manager setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'org_login'

# Models
class OrganizationalUser(UserMixin, db.Model):
    __tablename__ = 'organizational_users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    department = db.Column(db.String(100), nullable=False)
    department_name = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

@login_manager.user_loader
def load_user(user_id):
    return OrganizationalUser.query.get(int(user_id))

# Routes
@app.route('/')
def org_index():
    """Organizational homepage with department cards"""
    return render_template('org_index.html')

@app.route('/org_login', methods=['GET', 'POST'])
def org_login():
    """Department login"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '').strip()
        
        # Demo credentials
        valid_credentials = {
            'admin': {'password': 'admin123', 'dept': 'ADMIN', 'name': 'प्रशासन विभाग'},
            'scshs': {'password': 'scshs123', 'dept': 'SCSHS', 'name': 'श्री छत्रपति शिवाजी हायस्कूल'},
            'scssv': {'password': 'scssv123', 'dept': 'SCSSV', 'name': 'श्री छत्रपति शाहू सैनिक विद्यालय'},
            'jbs': {'password': 'jbs123', 'dept': 'JBS', 'name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल'},
            'santha': {'password': 'santha123', 'dept': 'SANTHA', 'name': 'संस्कृती संवर्धन मंडळ'},
            'mes': {'password': 'mes123', 'dept': 'MES', 'name': 'मिलिनियम एजुकेशन स्कूल'}
        }
        
        if username in valid_credentials and valid_credentials[username]['password'] == password:
            # Create or get user
            user = OrganizationalUser.query.filter_by(username=username).first()
            if not user:
                user = OrganizationalUser(
                    username=username,
                    department=valid_credentials[username]['dept'],
                    department_name=valid_credentials[username]['name']
                )
                db.session.add(user)
                db.session.commit()
            
            login_user(user)
            session['org_logged_in'] = True
            session['org_user'] = username
            session['org_department'] = valid_credentials[username]['dept']
            session['org_department_name'] = valid_credentials[username]['name']
            
            flash(f'{valid_credentials[username]["name"]} मध्ये स्वागत!', 'success')
            return redirect(url_for('org_dashboard'))
        else:
            flash('चुकीचे लॉगिन तपशील', 'danger')
    
    return redirect(url_for('org_index'))

@app.route('/org_dashboard')
@login_required
def org_dashboard():
    """Department dashboard"""
    if not session.get('org_logged_in'):
        return redirect(url_for('org_index'))
    
    return render_template('simple_org_dashboard.html', 
                         department=session.get('org_department'),
                         department_name=session.get('org_department_name'))

@app.route('/org_logout')
@login_required
def org_logout():
    """Logout"""
    logout_user()
    session.clear()
    flash('लॉगआउट यशस्वी', 'info')
    return redirect(url_for('org_index'))

# Fee Management Integration
@app.route('/fee')
def fee_management():
    """Redirect to fee management system"""
    return render_template('fee_redirect.html')

@app.route('/fee_system')
def fee_system():
    """Fee system login page"""
    return render_template('fee_login.html')

@app.route('/fee_login', methods=['POST'])
def fee_login():
    """Fee system login"""
    username = request.form.get('username', '').strip().lower()
    password = request.form.get('password', '').strip()
    
    # Fee system credentials
    fee_credentials = {
        'admin': 'admin123',
        'table1': 'table1123',
        'table2': 'table2123',
        'table3': 'table3123'
    }
    
    if username in fee_credentials and fee_credentials[username] == password:
        session['fee_logged_in'] = True
        session['fee_user'] = username
        flash('फी व्यवस्थापन प्रणाली मध्ये स्वागत!', 'success')
        return redirect(url_for('fee_dashboard'))
    else:
        flash('चुकीचे लॉगिन तपशील', 'danger')
        return redirect(url_for('fee_system'))

@app.route('/fee_dashboard')
def fee_dashboard():
    """Fee management dashboard"""
    if not session.get('fee_logged_in'):
        return redirect(url_for('fee_system'))
    
    return render_template('fee_dashboard.html', user=session.get('fee_user'))

def create_default_data():
    """Create default departments and users"""
    try:
        # Create departments
        departments = [
            {'code': 'ADMIN', 'name': 'प्रशासन विभाग', 'description': 'Central administration department'},
            {'code': 'SCSHS', 'name': 'श्री छत्रपति शिवाजी हायस्कूल', 'description': 'High school department'},
            {'code': 'SCSSV', 'name': 'श्री छत्रपति शाहू सैनिक विद्यालय', 'description': 'Sainik vidyalaya department'},
            {'code': 'JBS', 'name': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल', 'description': 'Junior basic school department'},
            {'code': 'SANTHA', 'name': 'संस्कृती संवर्धन मंडळ', 'description': 'Cultural development department'},
            {'code': 'MES', 'name': 'मिलिनियम एजुकेशन स्कूल', 'description': 'Millennium education school'}
        ]
        
        for dept_data in departments:
            dept = Department.query.filter_by(code=dept_data['code']).first()
            if not dept:
                dept = Department(**dept_data)
                db.session.add(dept)
        
        db.session.commit()
        print("✅ Default departments created")
        
    except Exception as e:
        print(f"❌ Error creating default data: {str(e)}")

if __name__ == '__main__':
    try:
        print("=" * 60)
        print("    संस्कृती संवर्धन मंडळ - Organizational System v9")
        print("=" * 60)
        print("🔧 Initializing organizational system...")
        
        with app.app_context():
            db.create_all()
            create_default_data()
            print("✅ Database initialized successfully")
        
        print("🌐 Starting server on http://localhost:5000")
        print("👥 Demo Credentials:")
        print("   Admin: admin / admin123")
        print("   SCSHS: scshs / scshs123")
        print("   SCSSV: scssv / scssv123")
        print("   JBS: jbs / jbs123")
        print("   SANTHA: santha / santha123")
        print("   MES: mes / mes123")
        print("=" * 60)
        
        # Auto-open browser
        def open_browser():
            time.sleep(2)
            try:
                webbrowser.open('http://localhost:5000')
                print("🌐 Browser opened automatically!")
            except:
                print("⚠️  Please manually open: http://localhost:5000")
        
        threading.Thread(target=open_browser, daemon=True).start()
        
        app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)
        
    except Exception as e:
        print(f"❌ Error starting system: {str(e)}")
        import traceback
        traceback.print_exc()
        input("Press Enter to close...")
        sys.exit(1)