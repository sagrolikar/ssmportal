import os
from datetime import datetime

def send_receipt_sms(student_name, mobile_number, receipt_number, total_amount, fee_category, school_name):
    """Log SMS details for offline mode - no internet required"""
    
    try:
        # Format SMS message in Marathi
        message_text = f"""
{school_name}
फी पावती SMS

विद्यार्थी: {student_name}
पावती क्र.: {receipt_number}
फी प्रकार: {fee_category}
रक्कम: ₹{total_amount}
दिनांक: {datetime.now().strftime('%d-%m-%Y')}

धन्यवाद!
        """.strip()
        
        # Create SMS log file in instance directory (offline mode)
        BASE_DIR = os.path.abspath(os.path.dirname(__file__))
        log_dir = os.path.join(BASE_DIR, 'instance')
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, 'sms_log.txt')
        
        # Log SMS details for offline operation
        log_entry = f"""
=== SMS LOG (OFFLINE MODE) ===
Date: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}
Mobile: {mobile_number}
Message: {message_text}
================================

"""
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
        
        print(f"SMS details logged for offline mode: {mobile_number}")
        return True
        
    except Exception as e:
        print(f"Error logging SMS details: {str(e)}")
        return False

def validate_mobile_number(mobile_number):
    """Validate mobile number format"""
    if not mobile_number:
        return False
    
    # Remove spaces and special characters
    mobile_number = ''.join(filter(str.isdigit, mobile_number))
    
    # Check if it's a valid 10-digit Indian mobile number
    if len(mobile_number) == 10 and mobile_number.startswith(('6', '7', '8', '9')):
        return True
    elif len(mobile_number) == 12 and mobile_number.startswith('91'):
        return True
    
    return False