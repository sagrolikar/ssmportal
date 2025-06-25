#!/usr/bin/env python3
import json
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

def migrate_data():
    # Load migration data
    with open('/tmp/migration_data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Connect to PostgreSQL
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        print("Starting data migration to cloud database...")
        
        # Migrate users first (referenced by other tables)
        print(f"Migrating {len(data['users'])} users...")
        for user in data['users']:
            cursor.execute("""
                INSERT INTO "user" (username, password_hash, table_name, is_active, is_admin, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (username) DO NOTHING
            """, (
                user['username'], user['password_hash'], user['table_name'],
                user['is_active'], user['is_admin'], user['created_at']
            ))
        
        # Migrate fee types
        print(f"Migrating {len(data['fee_types'])} fee types...")
        for fee_type in data['fee_types']:
            cursor.execute("""
                INSERT INTO fee_type (name, amount, category, created_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """, (
                fee_type['name'], fee_type['amount'], 
                fee_type['category'], fee_type['created_at']
            ))
        
        # Migrate students
        print(f"Migrating {len(data['students'])} students...")
        for student in data['students']:
            cursor.execute("""
                INSERT INTO student (name, roll_number, standard, division, admission_number, mobile_number, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (admission_number) DO NOTHING
            """, (
                student['name'], student['roll_number'], student['standard'],
                student['division'], student['admission_number'], 
                student['mobile_number'], student['created_at']
            ))
        
        # Get ID mappings for foreign keys
        cursor.execute("SELECT id, username FROM \"user\"")
        user_mapping = {row['username']: row['id'] for row in cursor.fetchall()}
        
        cursor.execute("SELECT id, admission_number FROM student")
        student_mapping = {row['admission_number']: row['id'] for row in cursor.fetchall()}
        
        cursor.execute("SELECT id, name FROM fee_type")
        fee_type_mapping = {row['name']: row['id'] for row in cursor.fetchall()}
        
        # Migrate receipts
        print(f"Migrating {len(data['receipts'])} receipts...")
        receipt_mapping = {}
        for receipt in data['receipts']:
            # Find student by looking up original student data
            original_student_id = receipt['student_id']
            student_admission = None
            for s in data['students']:
                if s['id'] == original_student_id:
                    student_admission = s['admission_number']
                    break
            
            if student_admission and student_admission in student_mapping:
                new_student_id = student_mapping[student_admission]
                
                # Find user mapping
                new_user_id = None
                if receipt.get('created_by_user_id'):
                    for u in data['users']:
                        if u['id'] == receipt['created_by_user_id']:
                            new_user_id = user_mapping.get(u['username'])
                            break
                
                cursor.execute("""
                    INSERT INTO receipt (receipt_number, fee_category, student_id, payment_date, 
                                       total_amount, payment_mode, payment_reference, created_by_user_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    receipt['receipt_number'], receipt['fee_category'], new_student_id,
                    receipt['payment_date'], receipt['total_amount'], receipt['payment_mode'],
                    receipt['payment_reference'], new_user_id
                ))
                
                new_receipt_id = cursor.fetchone()['id']
                receipt_mapping[receipt['id']] = new_receipt_id
        
        # Migrate fee payments
        print(f"Migrating {len(data['payments'])} fee payments...")
        for payment in data['payments']:
            # Find mappings
            original_student_id = payment['student_id']
            student_admission = None
            for s in data['students']:
                if s['id'] == original_student_id:
                    student_admission = s['admission_number']
                    break
            
            original_fee_type_id = payment['fee_type_id']
            fee_type_name = None
            for ft in data['fee_types']:
                if ft['id'] == original_fee_type_id:
                    fee_type_name = ft['name']
                    break
            
            if (student_admission in student_mapping and 
                fee_type_name in fee_type_mapping and 
                payment['receipt_id'] in receipt_mapping):
                
                new_student_id = student_mapping[student_admission]
                new_fee_type_id = fee_type_mapping[fee_type_name]
                new_receipt_id = receipt_mapping[payment['receipt_id']]
                
                # Find user mapping
                new_user_id = None
                if payment.get('created_by_user_id'):
                    for u in data['users']:
                        if u['id'] == payment['created_by_user_id']:
                            new_user_id = user_mapping.get(u['username'])
                            break
                
                cursor.execute("""
                    INSERT INTO fee_payment (student_id, fee_type_id, amount, payment_date, 
                                           receipt_id, created_by_user_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    new_student_id, new_fee_type_id, payment['amount'],
                    payment['payment_date'], new_receipt_id, new_user_id
                ))
        
        conn.commit()
        print("\n✓ Data migration completed successfully!")
        print("✓ डेटा migration यशस्वीरित्या पूर्ण झाली!")
        
        # Verify migration
        cursor.execute("SELECT COUNT(*) FROM student")
        student_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM receipt")
        receipt_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT SUM(total_amount) FROM receipt")
        total_amount = cursor.fetchone()[0] or 0
        
        print(f"\nMigration Summary:")
        print(f"Students: {student_count}")
        print(f"Receipts: {receipt_count}")
        print(f"Total Collection: ₹{total_amount:,.2f}")
        
    except Exception as e:
        conn.rollback()
        print(f"Error during migration: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    migrate_data()