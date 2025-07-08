from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class Organization(db.Model):
    """Model for managing multiple organizations under Sanskruti Samvardhan Mandal"""
    __tablename__ = 'organization'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)  # SCSHS, SCSSV, JBS, MES, KVK
    name = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(300), nullable=False)
    address = db.Column(db.Text, nullable=True)
    contact = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    established = db.Column(db.String(20), nullable=True)
    logo_path = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    students = db.relationship('Student', backref='organization', lazy=True)
    users = db.relationship('User', backref='organization', lazy=True)
    fee_types = db.relationship('FeeType', backref='organization', lazy=True)
    receipts = db.relationship('Receipt', backref='organization', lazy=True)
    
    def __repr__(self):
        return f"<Organization {self.code} - {self.name}>"

class User(UserMixin, db.Model):
    """Model for user authentication - multiple fee collection tables."""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    table_name = db.Column(db.String(50), nullable=False)  # Table1, Table2, Table3, Admin
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=True)  # Organization association
    department = db.Column(db.String(50), default="फी विभाग")  # Department like "लेखा विभाग", "फी विभाग", etc.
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
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=True)  # Organization association
    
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
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=True)  # Organization association
    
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
        return f"<FeePayment {self.fee_type.name} for {self.student.name}>"

class Receipt(db.Model):
    """Model representing a receipt for fee payments."""
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(20), unique=True, nullable=True)  # Unique receipt number with prefix
    fee_category = db.Column(db.String(50), default="नियमित फी")  # Fee category (Regular or Package)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=True)  # Organization association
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
        return f"<Receipt #{self.receipt_number} for {self.student.name}>"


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
