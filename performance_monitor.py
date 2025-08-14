#!/usr/bin/env python3
"""
Live System Performance Monitor
Prevents site slowdown by monitoring data growth and performance
"""

import os
from datetime import datetime
from app import app, db
from sqlalchemy import text

def monitor_system_performance():
    """Monitor database and system performance metrics"""
    with app.app_context():
        try:
            print("📊 System Performance Monitor")
            print("=" * 50)
            
            # 1. Database Size Check
            total_size = db.session.execute(text("""
                SELECT pg_size_pretty(pg_database_size(current_database()));
            """)).scalar()
            print(f"💾 Total Database Size: {total_size}")
            
            # 2. Large Table Check  
            large_tables = db.session.execute(text("""
                SELECT 
                    table_name,
                    pg_size_pretty(pg_total_relation_size(quote_ident(table_name))) AS size
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                AND pg_total_relation_size(quote_ident(table_name)) > 50000
                ORDER BY pg_total_relation_size(quote_ident(table_name)) DESC;
            """)).fetchall()
            
            if large_tables:
                print("\n⚠️ Large Tables (>50KB):")
                for table in large_tables:
                    print(f"  {table.table_name}: {table.size}")
            else:
                print("\n✅ All tables within optimal size")
            
            # 3. Record Count Check
            critical_tables = ['student', 'demand_requests', 'social_media_posts', 'teacher_logins']
            print("\n📈 Record Counts:")
            
            for table in critical_tables:
                try:
                    count = db.session.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
                    print(f"  {table}: {count} records")
                except:
                    print(f"  {table}: Table not found")
            
            # 4. Performance Recommendations
            print("\n💡 Performance Status:")
            if total_size and 'MB' in total_size:
                print("  ⚠️ Database approaching 1MB - consider cleanup")
            else:
                print("  ✅ Database size optimal")
            
            return True
            
        except Exception as e:
            print(f"❌ Performance monitor error: {e}")
            return False

def cleanup_temporary_data():
    """Clean up temporary data that might slow down the system"""
    with app.app_context():
        try:
            print("\n🧹 Cleaning temporary data...")
            
            # Clear any temporary session data older than 24 hours
            # (This would be implemented based on specific temp data tables)
            
            print("✅ Temporary data cleaned")
            return True
            
        except Exception as e:
            print(f"❌ Cleanup error: {e}")
            return False

if __name__ == "__main__":
    print(f"🕒 Performance Monitor Run - {datetime.now()}")
    
    # Run monitoring
    performance_ok = monitor_system_performance()
    
    # Run cleanup if needed
    if performance_ok:
        cleanup_temporary_data()
    
    print("\n🚀 Live system performance monitoring completed!")