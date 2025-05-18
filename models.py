from app import db
from datetime import datetime

class Student(db.Model):
    """Model representing a student."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    standard = db.Column(db.String(10), nullable=False)  # Class/Standard
    division = db.Column(db.String(10), nullable=False)
    admission_number = db.Column(db.String(20), unique=True, nullable=False)
    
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
    
    def __repr__(self):
        return f"<FeePayment {self.fee_type.name} for {self.student.name}>"

class Receipt(db.Model):
    """Model representing a receipt for fee payments."""
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    total_amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(50), nullable=False)  # Cash, Online, etc.
    payment_reference = db.Column(db.String(100), nullable=True)  # Reference number for online payments
    
    # Relationships
    fee_payments = db.relationship('FeePayment', backref='receipt', lazy=True)
    
    def __repr__(self):
        return f"<Receipt #{self.id} for {self.student.name}>"
