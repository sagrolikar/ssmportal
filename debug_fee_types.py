#!/usr/bin/env python3
"""Debug script to check fee types in database"""

from app import app, db
from models import FeeType

def check_fee_types():
    with app.app_context():
        print("=== All Fee Types in Database ===")
        fee_types = FeeType.query.all()
        
        for fee_type in fee_types:
            print(f"ID: {fee_type.id}, Name: {fee_type.name}, Category: {fee_type.category}, Amount: {fee_type.amount}")
        
        print(f"\nTotal fee types: {len(fee_types)}")
        
        # Check specifically for regular fees
        print("\n=== नियमित फी Category ===")
        regular_fees = FeeType.query.filter_by(category="नियमित फी").all()
        for fee in regular_fees:
            print(f"- {fee.name} (₹{fee.amount})")

if __name__ == "__main__":
    check_fee_types()