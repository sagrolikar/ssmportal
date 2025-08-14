#!/usr/bin/env python3
"""
Database Cleanup and Optimization Script for Live System
Performance optimization to prevent site slowdown
"""

import os
from datetime import datetime, timedelta
from app import app, db
from models import *
from sqlalchemy import text, func

def cleanup_old_data():
    """Remove old unnecessary data to keep database lean"""
    with app.app_context():
        try:
            print("🔧 Starting database cleanup...")
            
            # 1. Clean up old SMS logs (keep only last 30 days)
            cutoff_date = datetime.now() - timedelta(days=30)
            old_sms = db.session.execute(text("""
                DELETE FROM sms_logs 
                WHERE created_at < :cutoff_date
            """), {'cutoff_date': cutoff_date})
            
            # 2. Archive old coordination topics (older than 90 days)
            archive_date = datetime.now() - timedelta(days=90)
            old_topics = db.session.execute(text("""
                UPDATE coordination_topics 
                SET status = 'archived'
                WHERE created_at < :archive_date AND status != 'archived'
            """), {'archive_date': archive_date})
            
            # 3. Clean up old announcements (keep only last 60 days active)
            announcement_cutoff = datetime.now() - timedelta(days=60)
            old_announcements = db.session.execute(text("""
                UPDATE announcements 
                SET status = 'expired'
                WHERE created_at < :cutoff_date AND status = 'active'
            """), {'cutoff_date': announcement_cutoff})
            
            db.session.commit()
            print("✅ Database cleanup completed successfully")
            
        except Exception as e:
            print(f"❌ Database cleanup error: {e}")
            db.session.rollback()

def optimize_database_indexes():
    """Add indexes for better query performance"""
    with app.app_context():
        try:
            print("🚀 Optimizing database indexes...")
            
            # Critical indexes for performance
            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_student_standard ON student(standard);",
                "CREATE INDEX IF NOT EXISTS idx_student_admission ON student(admission_number);",
                "CREATE INDEX IF NOT EXISTS idx_fee_payment_date ON fee_payment(payment_date);",
                "CREATE INDEX IF NOT EXISTS idx_demand_status ON demand_requests(status);",
                "CREATE INDEX IF NOT EXISTS idx_demand_department ON demand_requests(department);",
                "CREATE INDEX IF NOT EXISTS idx_social_media_dept ON social_media_posts(department);",
                "CREATE INDEX IF NOT EXISTS idx_teacher_dept ON teacher_logins(department);",
                "CREATE INDEX IF NOT EXISTS idx_events_date ON events(event_date);",
            ]
            
            for index_sql in indexes:
                db.session.execute(text(index_sql))
            
            db.session.commit()
            print("✅ Database indexes optimized")
            
        except Exception as e:
            print(f"❌ Index optimization error: {e}")
            db.session.rollback()

def get_database_stats():
    """Get current database statistics"""
    with app.app_context():
        try:
            # Get table sizes
            result = db.session.execute(text("""
                SELECT 
                    table_name,
                    pg_size_pretty(pg_total_relation_size(quote_ident(table_name))) AS size,
                    (SELECT COUNT(*) FROM information_schema.tables WHERE table_name = t.table_name) as row_count
                FROM information_schema.tables t
                WHERE table_schema = 'public'
                ORDER BY pg_total_relation_size(quote_ident(table_name)) DESC
                LIMIT 10;
            """))
            
            print("\n📊 Database Statistics:")
            print("-" * 40)
            for row in result:
                print(f"{row.table_name}: {row.size}")
            
            # Get total database size
            total_size = db.session.execute(text("""
                SELECT pg_size_pretty(pg_database_size(current_database()));
            """)).scalar()
            
            print(f"\n💾 Total Database Size: {total_size}")
            
        except Exception as e:
            print(f"❌ Stats error: {e}")

def monitor_query_performance():
    """Monitor slow queries and suggest optimizations"""
    with app.app_context():
        try:
            # Enable query stats (if not already enabled)
            db.session.execute(text("CREATE EXTENSION IF NOT EXISTS pg_stat_statements;"))
            db.session.commit()
            print("✅ Query monitoring enabled")
            
        except Exception as e:
            print(f"⚠️ Query monitoring setup: {e}")

if __name__ == "__main__":
    print("🔧 Database Maintenance for Live System")
    print("=" * 50)
    
    # Get current stats
    get_database_stats()
    
    # Optimize indexes
    optimize_database_indexes()
    
    # Clean up old data
    cleanup_old_data()
    
    # Enable monitoring
    monitor_query_performance()
    
    print("\n✅ Database optimization completed!")
    print("🚀 Site performance should be maintained")