from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(UserMixin, db.Model):
    """Model for user authentication - multiple fee collection tables."""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    table_name = db.Column(db.String(50), nullable=False)  # Table1, Table2, Table3, Admin
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)  # Admin permissions
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship to track which payments were made by this user
    fee_payments = db.relationship('FeePayment', backref='created_by_user', lazy=True)
    receipts = db.relationship('Receipt', backref='created_by_user', lazy=True)
    
    def set_password(self, password):
        """Set password hash."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password matches."""
        return check_password_hash(self.password_hash, password)
    
    @property
    def is_active(self):
        """Return user active status."""
        return self.active
    
    def __repr__(self):
        return f"<User {self.username} - {self.table_name}>"

class Student(db.Model):
    """Model representing a student."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    standard = db.Column(db.String(10), nullable=False)  # Class/Standard
    division = db.Column(db.String(10), nullable=False)
    admission_number = db.Column(db.String(20), unique=True, nullable=False)
    mobile_number = db.Column(db.String(15), nullable=True)  # Mobile number for SMS
    
    # Relationships
    fee_payments = db.relationship('FeePayment', backref='student', lazy=True)
    receipts = db.relationship('Receipt', backref='student', lazy=True)
    
    def __repr__(self):
        return f"<Student {self.name} ({self.standard}-{self.division})>"

class FeeType(db.Model):
    """Model representing a type of fee."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False, default=0.0)
    category = db.Column(db.String(50), default="नियमित फी")  # Category like "Regular", "Special", etc.
    
    # Relationships
    fee_payments = db.relationship('FeePayment', backref='fee_type', lazy=True, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<FeeType {self.name} ({self.amount})>"

class FeePayment(db.Model):
    """Model representing a payment of a specific fee type."""
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    fee_type_id = db.Column(db.Integer, db.ForeignKey('fee_type.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    receipt_id = db.Column(db.Integer, db.ForeignKey('receipt.id'), nullable=False)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Track which user/table created this payment
    
    def __repr__(self):
        fee_name = self.fee_type.name if self.fee_type else 'Unknown Fee'
        student_name = self.student.name if self.student else 'Unknown Student'
        return f"<FeePayment {fee_name} for {student_name}>"

class Receipt(db.Model):
    """Model representing a receipt for fee payments."""
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(20), unique=True, nullable=True)  # Unique receipt number with prefix
    fee_category = db.Column(db.String(50), default="नियमित फी")  # Fee category (Regular or Package)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    total_amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(50), nullable=False)  # Cash, Online, etc.
    payment_reference = db.Column(db.String(100), nullable=True)  # Reference number for online payments
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Track which user/table created this receipt
    
    # Relationships
    fee_payments = db.relationship('FeePayment', backref='receipt', lazy=True)
    
    def get_receipt_prefix(self):
        """Return the prefix based on fee category"""
        if self.fee_category == "पॅकेज फी":
            return "PKG"
        else:
            return "NIY"  # Changed from NIF to NIY for नियमित फी
    
    def generate_receipt_number(self):
        """Generate a unique receipt number with prefix"""
        if not self.receipt_number:
            prefix = self.get_receipt_prefix()
            
            # Use a database transaction to ensure thread safety
            # Only count committed receipts with the SAME prefix
            existing_receipts = db.session.query(Receipt.receipt_number).filter(
                Receipt.receipt_number.like(f"{prefix}%"),
                Receipt.receipt_number.isnot(None)
            ).all()
            
            # Extract numbers and find the highest one for this specific prefix
            max_num = 0
            for receipt in existing_receipts:
                if receipt.receipt_number and len(receipt.receipt_number) == 7:
                    try:
                        num_part = receipt.receipt_number[3:]  # Get last 4 digits
                        num = int(num_part)
                        max_num = max(max_num, num)
                    except (ValueError, IndexError):
                        continue
            
            # Next number is max + 1 (ensures no gaps for each prefix separately)
            next_num = max_num + 1
            
            # Format: PREFIX + zero-padded 4-digit number
            self.receipt_number = f"{prefix}{next_num:04d}"
            
            # Mark the object as dirty to ensure it gets saved
            db.session.merge(self)
            
        return self.receipt_number
    
    def __repr__(self):
        student_name = self.student.name if self.student else 'Unknown Student'
        return f"<Receipt #{self.receipt_number} for {student_name}>"


class ClassMaster(db.Model):
    """Model for managing class options"""
    __tablename__ = 'class_master'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f'<ClassMaster {self.name}>'


class DivisionMaster(db.Model):
    """Model for managing division options"""
    __tablename__ = 'division_master'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f'<DivisionMaster {self.name}>'


class DemandRequest(db.Model):
    """Model for managing department demands/requests"""
    __tablename__ = 'demand_requests'
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    department = db.Column(db.String(50), nullable=False)  # SCSHS, SCSSV, JBS, SANTHA, MES, ADMIN
    estimated_amount = db.Column(db.Float, nullable=False)
    priority = db.Column(db.String(20), default='medium')  # high, medium, low
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    contractor_details = db.Column(db.Text)  # Contractor/supplier info
    required_date = db.Column(db.Date)
    requested_by = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Purchase tracking fields
    purchase_decision = db.Column(db.String(50), default='pending')  # approved, rejected, pending, ordered
    rejection_reason = db.Column(db.Text)  # Why rejected (e.g., white board ka nakarle)
    approval_date = db.Column(db.Date)  # Kadhi manjur jhale
    approved_by = db.Column(db.String(100))  # Konani manjur kele
    
    # Supplier/Vendor details
    selected_supplier = db.Column(db.String(200))  # Konakadun ghet ahot
    supplier_contact = db.Column(db.String(100))
    quoted_amount = db.Column(db.Float)  # Final rate
    
    # Delivery tracking
    expected_delivery_date = db.Column(db.Date)  # Kadhi malnar
    actual_delivery_date = db.Column(db.Date)  # Actual delivery
    delivery_status = db.Column(db.String(50), default='pending')  # pending, shipped, delivered
    
    # Purchase order reference
    po_number = db.Column(db.String(50))  # Reference to purchase order
    tracking_notes = db.Column(db.Text)  # Additional tracking information
    
    # QC Meeting Fields - Quality Control related information
    qc_meeting_date = db.Column(db.Date)  # QC meeting date
    qc_mudda_kramank = db.Column(db.String(50))  # QC मुद्दा क्रमांक
    qc_meeting_document = db.Column(db.String(255))  # QC meeting page upload filename
    qc_meeting_link = db.Column(db.String(500))  # Google Drive link for QC meeting ठराव
    
    # Relationships
    attachments = db.relationship('DemandAttachment', backref='demand', lazy=True, cascade="all, delete-orphan")
    
    @property
    def department_name(self):
        """Get full department name"""
        dept_names = {
            'SCSHS': 'श्री छत्रपति शिवाजी हायस्कूल',
            'SCSSV': 'राजश्री श्री छत्रपति शाहू सैनिक विद्यालय', 
            'JBS': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल',
            'SANTHA': 'संस्कृति संवर्धन मंडळ - संस्था',
            'MES': 'मिलिनियम स्कूल',
            'ADMIN': 'प्रशासन विभाग'
        }
        return dept_names.get(self.department, self.department)
    
    @property 
    def quotations(self):
        """Check if quotations are available"""
        try:
            return len([att for att in self.attachments if att.filename and ('quotation' in att.filename.lower() or 'rate' in att.filename.lower())]) > 0
        except:
            return False
    
    def __repr__(self):
        return f'<DemandRequest {self.item_name} - {self.department}>'


class DemandAttachment(db.Model):
    """Model for demand request attachments"""
    __tablename__ = 'demand_attachments'
    id = db.Column(db.Integer, primary_key=True)
    demand_id = db.Column(db.Integer, db.ForeignKey('demand_requests.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50))  # pdf, image, document
    uploaded_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f'<DemandAttachment {self.filename}>'


class PurchaseOrder(db.Model):
    """Model for managing purchase orders"""
    __tablename__ = 'purchase_orders'
    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(50), unique=True, nullable=False)  # PO/2025/001
    supplier_name = db.Column(db.String(200), nullable=False)
    supplier_contact = db.Column(db.String(100))
    supplier_address = db.Column(db.Text)
    supplier_gst = db.Column(db.String(20))
    
    department = db.Column(db.String(50), nullable=False)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    final_amount = db.Column(db.Float, nullable=False, default=0.0)
    
    order_date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    expected_delivery = db.Column(db.Date)
    status = db.Column(db.String(20), default='pending')  # pending, approved, ordered, received, paid
    payment_status = db.Column(db.String(20), default='unpaid')  # unpaid, partial, paid
    
    ordered_by = db.Column(db.String(100), nullable=False)
    approved_by = db.Column(db.String(100))
    approval_date = db.Column(db.Date)
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    items = db.relationship('PurchaseItem', backref='purchase_order', lazy=True, cascade="all, delete-orphan")
    bills = db.relationship('PurchaseBill', backref='purchase_order', lazy=True)
    
    @property
    def department_name(self):
        """Get full department name"""
        dept_names = {
            'SCSHS': 'श्री छत्रपति शिवाजी हायस्कूल',
            'SCSSV': 'राजश्री श्री छत्रपति शाहू सैनिक विद्यालय', 
            'JBS': 'श्री छत्रपति शिवाजी जुनियर बेसिक स्कूल',
            'SANTHA': 'संस्कृति संवर्धन मंडळ - संस्था',
            'MES': 'मिलिनियम स्कूल',
            'ADMIN': 'प्रशासन विभाग'
        }
        return dept_names.get(self.department, self.department)
    
    def generate_po_number(self):
        """Generate unique PO number"""
        from datetime import datetime
        year = datetime.now().year
        last_po = PurchaseOrder.query.filter(
            PurchaseOrder.po_number.like(f'PO/{year}/%')
        ).order_by(PurchaseOrder.id.desc()).first()
        
        if last_po:
            last_num = int(last_po.po_number.split('/')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
            
        return f'PO/{year}/{new_num:03d}'
    
    def __repr__(self):
        return f'<PurchaseOrder {self.po_number} - {self.supplier_name}>'


class PurchaseItem(db.Model):
    """Model for purchase order items"""
    __tablename__ = 'purchase_items'
    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    
    item_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    quantity = db.Column(db.Integer, nullable=False)
    unit = db.Column(db.String(20), default='नग')  # नग, किलो, लिटर, etc.
    rate_per_unit = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    
    received_quantity = db.Column(db.Integer, default=0)
    pending_quantity = db.Column(db.Integer, default=0)
    
    def __repr__(self):
        return f'<PurchaseItem {self.item_name} - {self.quantity} {self.unit}>'


class PurchaseBill(db.Model):
    """Model for supplier bills"""
    __tablename__ = 'purchase_bills'
    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    
    bill_number = db.Column(db.String(100), nullable=False)
    bill_date = db.Column(db.Date, nullable=False)
    bill_amount = db.Column(db.Float, nullable=False)
    tax_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    
    payment_terms = db.Column(db.String(100))  # 30 days, immediate, etc.
    due_date = db.Column(db.Date)
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, overdue
    payment_date = db.Column(db.Date)
    payment_mode = db.Column(db.String(50))  # cash, cheque, bank transfer, etc.
    payment_reference = db.Column(db.String(100))
    
    received_by = db.Column(db.String(100), nullable=False)
    verified_by = db.Column(db.String(100))
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f'<PurchaseBill {self.bill_number} - ₹{self.total_amount}>'


class StockItem(db.Model):
    """Model for department stock items uploaded via Excel."""
    __tablename__ = 'stock_items'
    
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(100), nullable=False)  # SCSHS, BBA, TCS, SCSSV, JBS, MES, KVK, UVK, UAC, VSC, GHM
    sub_department = db.Column(db.String(255), nullable=True, default='मुख्य विभाग')  # Sub-department for organizational hierarchy
    item_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=True)  # Item category
    quantity = db.Column(db.Integer, nullable=False, default=0)
    unit = db.Column(db.String(50), nullable=True)  # पीस, किलो, etc.
    rate_per_unit = db.Column(db.Float, nullable=True, default=0.0)
    total_value = db.Column(db.Float, nullable=True, default=0.0)
    purchase_date = db.Column(db.Date, nullable=True)
    supplier_name = db.Column(db.String(200), nullable=True)
    condition_status = db.Column(db.String(50), nullable=True)  # चांगली, मध्यम, खराब
    location = db.Column(db.String(200), nullable=True)  # Storage location
    remarks = db.Column(db.Text, nullable=True)
    uploaded_by = db.Column(db.String(100), nullable=True)
    uploaded_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    
    def __repr__(self):
        return f"<StockItem {self.item_name} - {self.department}>"

class DepartmentStockStatus(db.Model):
    """Track department stock upload status and reasons for not uploading"""
    __tablename__ = 'department_stock_status'
    
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(100), nullable=False, unique=True)
    has_uploaded_stock = db.Column(db.Boolean, default=False)
    last_upload_date = db.Column(db.DateTime)
    upload_count = db.Column(db.Integer, default=0)
    not_uploaded_reason = db.Column(db.Text)  # कारण जर upload केले नसेल
    status_updated_by = db.Column(db.String(100))
    status_updated_at = db.Column(db.DateTime, default=datetime.now)
    notes = db.Column(db.Text)  # Additional notes
    
    def __repr__(self):
        return f"<DepartmentStockStatus {self.department} - Uploaded: {self.has_uploaded_stock}>"

class Alumni(db.Model):
    """Model for Alumni Management System - QR Registration Data"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    batch_year = db.Column(db.String(10), nullable=False)
    profession = db.Column(db.String(100), nullable=False)
    mobile = db.Column(db.String(15), nullable=False)
    department = db.Column(db.String(50), default='Unknown')
    class_type = db.Column(db.String(20), default='Unknown')
    district = db.Column(db.String(50), default='Unknown')
    address = db.Column(db.Text, default='Unknown')
    current_job = db.Column(db.String(100), default='Unknown')
    office = db.Column(db.String(100), default='Unknown')
    position = db.Column(db.String(100), default='Unknown')
    current_dept = db.Column(db.String(100), default='Unknown')
    registration_date = db.Column(db.DateTime, default=datetime.now)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<Alumni {self.name} - {self.batch_year} - {self.profession}>"

# Utkarsh Food Processing Business Models
class UtkarshProduction(db.Model):
    """Model for food processing production tracking"""
    __tablename__ = 'utkarsh_production'
    
    id = db.Column(db.Integer, primary_key=True)
    product_type = db.Column(db.String(50), nullable=False)  # pickle, juice, household
    product_name = db.Column(db.String(100), nullable=False)
    production_date = db.Column(db.Date, nullable=False)
    quantity = db.Column(db.Float, nullable=False)  # kg/liter
    rate_per_unit = db.Column(db.Float, nullable=False)
    total_cost = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<UtkarshProduction {self.product_name} - {self.quantity} units>"

class UtkarshCanteenBill(db.Model):
    """Model for Visava Canteen daily employee billing"""
    __tablename__ = 'utkarsh_canteen_bills'
    
    id = db.Column(db.Integer, primary_key=True)
    employee_name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    mobile_number = db.Column(db.String(15), nullable=True)
    bill_date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    
    # Food items count
    tea_count = db.Column(db.Integer, default=0)
    coffee_count = db.Column(db.Integer, default=0) 
    breakfast_count = db.Column(db.Integer, default=0)
    lunch_count = db.Column(db.Integer, default=0)
    
    # Calculated amounts (₹5, ₹8, ₹15, ₹25)
    tea_amount = db.Column(db.Float, default=0.0)
    coffee_amount = db.Column(db.Float, default=0.0)
    breakfast_amount = db.Column(db.Float, default=0.0)
    lunch_amount = db.Column(db.Float, default=0.0)
    
    total_amount = db.Column(db.Float, nullable=False)
    sms_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def calculate_amounts(self):
        """Calculate amounts based on fixed rates"""
        self.tea_amount = self.tea_count * 5
        self.coffee_amount = self.coffee_count * 8
        self.breakfast_amount = self.breakfast_count * 15
        self.lunch_amount = self.lunch_count * 25
        self.total_amount = self.tea_amount + self.coffee_amount + self.breakfast_amount + self.lunch_amount
    
    def __repr__(self):
        return f"<UtkarshCanteenBill {self.employee_name} - ₹{self.total_amount}>"

class UtkarshCustomer(db.Model):
    """Model for product selling customer management"""
    __tablename__ = 'utkarsh_customers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    mobile_number = db.Column(db.String(15), nullable=True)
    address = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    sales = db.relationship('UtkarshSale', backref='customer', lazy=True)
    
    def __repr__(self):
        return f"<UtkarshCustomer {self.name}>"

class UtkarshSale(db.Model):
    """Model for product sales tracking"""
    __tablename__ = 'utkarsh_sales'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('utkarsh_customers.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    quantity_sold = db.Column(db.Float, nullable=False)
    rate_per_unit = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    sale_location = db.Column(db.String(100), nullable=True)
    sale_date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<UtkarshSale {self.product_name} - ₹{self.total_amount}>"

# Subject Management Model - For Custom Subjects
class Subject(db.Model):
    """Model for storing custom subjects for different exam types"""
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # Subject name like "समाजिक शास्त्र"
    code = db.Column(db.String(20), nullable=True)  # Subject code like "MAT", "ENG"
    standard = db.Column(db.String(10), nullable=False)  # e.g., "5th"
    division = db.Column(db.String(10), nullable=False)  # e.g., "A"
    exam_type = db.Column(db.String(20), nullable=False)  # "घटक चाचणी", "प्रथम सत्र", "द्वितीय सत्र"
    max_marks = db.Column(db.Integer, nullable=True, default=100)  # Maximum marks for subject
    department = db.Column(db.String(20), nullable=False, default='SCSHS')  # Department isolation: SCSHS, SCSSV, JBS, etc.
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<Subject {self.name} - {self.standard} {self.division} ({self.exam_type}) [{self.department}]>"
