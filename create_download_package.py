#!/usr/bin/env python3
"""
Create downloadable package for offline fee management system
"""

import os
import zipfile
import shutil
from pathlib import Path

def create_offline_package():
    """Create a clean downloadable package"""
    
    print("Creating offline package...")
    
    # Files to include
    include_files = [
        'app.py',
        'main.py', 
        'models.py',
        'config.py',
        'sms_service.py',
        'run_completely_offline.py',
        'offline_setup.py',
        'OFFLINE_SYSTEM_INFO.txt',
        'Complete_Student_Template.xlsx',
        'templates/',
        'static/',
        'pyproject.toml',
        'README.md'
    ]
    
    # Files to exclude
    exclude_patterns = [
        '*.pyc',
        '__pycache__',
        '.git',
        'instance',
        '*.tar.gz',
        'cookies.txt',
        'fee_management_system_final*',
        'attached_assets'
    ]
    
    package_name = 'sanskruti_fee_management_offline'
    zip_filename = f'{package_name}.zip'
    
    # Create zip file
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        
        # Add individual files
        for item in include_files:
            if os.path.exists(item):
                if os.path.isfile(item):
                    zipf.write(item, f'{package_name}/{item}')
                    print(f"Added file: {item}")
                elif os.path.isdir(item):
                    # Add directory contents
                    for root, dirs, files in os.walk(item):
                        # Skip excluded directories
                        dirs[:] = [d for d in dirs if not any(d.startswith(ep) for ep in exclude_patterns)]
                        
                        for file in files:
                            # Skip excluded files
                            if not any(file.endswith(ep.replace('*', '')) for ep in exclude_patterns):
                                file_path = os.path.join(root, file)
                                arc_path = f'{package_name}/{file_path}'
                                zipf.write(file_path, arc_path)
                                print(f"Added: {file_path}")
        
        # Add setup instructions
        setup_instructions = """
संस्कृती संवर्धन मंडळ - ऑफलाइन फी व्यवस्थापन सिस्टम
===================================================

SETUP INSTRUCTIONS / सेटअप सूचना:

1. Extract this zip file / हे zip file extract करा
2. Install Python 3.8+ / Python 3.8+ install करा
3. Open terminal/command prompt in extracted folder
4. Run: pip install flask flask-sqlalchemy flask-login openpyxl pandas weasyprint
5. Run: python run_completely_offline.py
6. Open browser: http://192.168.31.191:5000
7. Login: admin / admin123

FEATURES / वैशिष्ट्ये:
- Completely offline operation / पूर्णपणे ऑफलाइन
- Receipt numbering: NIY0001, PKG0001
- Online payment serials: 0001, 0002  
- Student management / विद्यार्थी व्यवस्थापन
- Fee collection / फी संकलन
- Reports & Excel export / अहवाल आणि Excel निर्यात
- SMS logging (offline mode) / SMS लॉगिंग

DEVELOPER: @Shitalkumar Joshi CVR Lab SSM
DATE: 16-06-2025
"""
        
        zipf.writestr(f'{package_name}/SETUP_INSTRUCTIONS.txt', setup_instructions)
    
    print(f"\n✓ Package created: {zip_filename}")
    print(f"✓ Package size: {os.path.getsize(zip_filename) / 1024 / 1024:.2f} MB")
    
    return zip_filename

if __name__ == '__main__':
    filename = create_offline_package()
    print(f"\nDownload ready: {filename}")