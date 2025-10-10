#!/usr/bin/env python3
"""
Add database indexes to improve marks query performance
This script adds indexes on frequently queried columns in marks tables
"""
import os
from organization_app import app, db

def add_performance_indexes():
    """Add indexes to marks tables for better query performance"""
    
    with app.app_context():
        print("🔧 Adding performance indexes to marks tables...")
        
        try:
            # Add indexes for GhatakMarks table
            # Index for queries by roll_no and standard (most common query pattern)
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_ghatak_roll_std ON ghatak_marks(roll_no, standard)'
            ))
            print("✅ Added index: idx_ghatak_roll_std")
            
            # Index for queries by standard and division (class-wise queries)
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_ghatak_std_div ON ghatak_marks(standard, division)'
            ))
            print("✅ Added index: idx_ghatak_std_div")
            
            # Index for queries by standard, division, test_no (test-wise queries)
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_ghatak_std_div_test ON ghatak_marks(standard, division, test_no)'
            ))
            print("✅ Added index: idx_ghatak_std_div_test")
            
            # Add indexes for FirstTermMarks table
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_first_roll_std ON first_term_marks(roll_no, standard)'
            ))
            print("✅ Added index: idx_first_roll_std")
            
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_first_std_div ON first_term_marks(standard, division)'
            ))
            print("✅ Added index: idx_first_std_div")
            
            # Add indexes for SecondTermMarks table
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_second_roll_std ON second_term_marks(roll_no, standard)'
            ))
            print("✅ Added index: idx_second_roll_std")
            
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_second_std_div ON second_term_marks(standard, division)'
            ))
            print("✅ Added index: idx_second_std_div")
            
            # Add index for StudentData table (for faster student lookups)
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_student_data_class ON student_data(standard, division)'
            ))
            print("✅ Added index: idx_student_data_class")
            
            # Add index for Subject table (for faster subject lookups)
            db.session.execute(db.text(
                'CREATE INDEX IF NOT EXISTS idx_subject_std_div ON subjects(standard, division, exam_type)'
            ))
            print("✅ Added index: idx_subject_std_div")
            
            db.session.commit()
            print("💾 All indexes committed successfully!")
            print("🚀 Database performance improved - queries will be much faster now!")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error adding indexes: {e}")
            raise

if __name__ == "__main__":
    add_performance_indexes()
