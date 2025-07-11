# Complete offline system exactly like online - for backward compatibility
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Use the main app for backward compatibility
from app import app

if __name__ == '__main__':
    try:
        print("=" * 60)
        print("    संस्कृती संवर्धन मंडळ - Complete System v9")
        print("=" * 60)
        print("🔧 Initializing system...")
        
        with app.app_context():
            from app import db
            db.create_all()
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
        import webbrowser
        import threading
        import time
        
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