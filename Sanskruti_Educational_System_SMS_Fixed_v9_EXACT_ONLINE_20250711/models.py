from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='user')
    department = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20), unique=True, nullable=False)
    class_name = db.Column(db.String(10), nullable=False)
    division = db.Column(db.String(10), nullable=False)
    gr_no = db.Column(db.String(20), unique=True)
    student_id = db.Column(db.String(20), unique=True)
    
    # Names
    marathi_name = db.Column(db.String(100), nullable=False)
    english_name = db.Column(db.String(100), nullable=False)
    
    # Parent details
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    
    # Contact information
    mobile = db.Column(db.String(15))
    address = db.Column(db.Text)
    village = db.Column(db.String(50))
    
    # Student details
    caste = db.Column(db.String(50))
    gender = db.Column(db.String(10))
    date_of_birth = db.Column(db.Date)
    
    # Bank details
    bank_account = db.Column(db.String(50))
    ifsc_code = db.Column(db.String(20))
    
    # Fee information
    regular_fee = db.Column(db.Float, default=0.0)
    package_fee = db.Column(db.Float, default=0.0)
    
    # Academic information
    subjects = db.Column(db.Text)  # JSON string of subjects
    
    # Marks for different exams
    first_exam_marks = db.Column(db.Text)  # JSON string of subject-wise marks
    second_exam_marks = db.Column(db.Text)  # JSON string of subject-wise marks
    unit_test_marks = db.Column(db.Text)  # JSON string of subject-wise marks
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class FeeType(db.Model):
    __tablename__ = 'fee_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), default='Regular')  # Regular or Package
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Receipt(db.Model):
    __tablename__ = 'receipts'
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(20), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(20), default='Cash')  # Cash, Online, Bank Transfer
    utr_number = db.Column(db.String(50))  # For online payments
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    collected_by = db.Column(db.String(50))  # Table1, Table2, Table3, Admin
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    student = db.relationship('Student', backref='receipts')

class FeePayment(db.Model):
    __tablename__ = 'fee_payments'
    id = db.Column(db.Integer, primary_key=True)
    receipt_id = db.Column(db.Integer, db.ForeignKey('receipts.id'), nullable=False)
    fee_type_id = db.Column(db.Integer, db.ForeignKey('fee_types.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    receipt = db.relationship('Receipt', backref='fee_payments')
    fee_type = db.relationship('FeeType', backref='payments')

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

class PurchaseItem(db.Model):
    __tablename__ = 'purchase_items'
    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PurchaseBill(db.Model):
    __tablename__ = 'purchase_bills'
    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    bill_number = db.Column(db.String(50), nullable=False)
    bill_date = db.Column(db.DateTime, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    gst_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    payment_status = db.Column(db.String(50), default='प्रलंबित')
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