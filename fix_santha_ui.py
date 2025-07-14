#!/usr/bin/env python3
"""
Script to clean SANTHA department redundant overview sections
"""

def fix_santha_template():
    with open('templates/simple_org_dashboard.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remove all SANTHA overview cards and redundant dashboard info
    lines = content.split('\n')
    new_lines = []
    skip_mode = False
    
    for i, line in enumerate(lines):
        # Skip overview cards sections
        if 'सर्व विभागांची एकत्रित माहिती' in line:
            skip_mode = True
            continue
        elif 'Alumni Portal उघडा' in line:
            skip_mode = True
            continue
        elif 'झटपट कार्ये' in line:
            skip_mode = True
            continue
        elif skip_mode and ('{% endif %}' in line or 'Construction Department Tab' in line):
            skip_mode = False
            if 'Construction Department Tab' in line:
                new_lines.append(line)
            continue
        
        if not skip_mode:
            new_lines.append(line)
    
    # Write cleaned content
    with open('templates/simple_org_dashboard.html', 'w', encoding='utf-8') as f:
        f.write('\n'.join(new_lines))
    
    print("✅ SANTHA UI cleaned successfully!")

if __name__ == "__main__":
    fix_santha_template()