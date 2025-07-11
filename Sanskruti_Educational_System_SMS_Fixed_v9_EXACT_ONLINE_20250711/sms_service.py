# SMS Service for offline system (mock service)
import re

def validate_mobile_number(mobile):
    """Validate Indian mobile number"""
    if not mobile:
        return False
    
    # Remove spaces and special characters
    mobile = re.sub(r'[^\d+]', '', mobile)
    
    # Check if it's a valid Indian mobile number
    if mobile.startswith('+91'):
        mobile = mobile[3:]
    elif mobile.startswith('91') and len(mobile) == 12:
        mobile = mobile[2:]
    
    return len(mobile) == 10 and mobile.startswith(('6', '7', '8', '9'))

def send_receipt_sms(mobile, receipt_data):
    """Mock SMS service for offline system"""
    try:
        if not validate_mobile_number(mobile):
            return {'success': False, 'message': 'Invalid mobile number'}
        
        # Mock SMS sending
        print(f"SMS would be sent to {mobile}")
        print(f"Receipt: {receipt_data.get('receipt_number', 'N/A')}")
        print(f"Amount: ₹{receipt_data.get('total_amount', 0)}")
        
        return {'success': True, 'message': 'SMS sent successfully (mock)'}
    
    except Exception as e:
        return {'success': False, 'message': f'Error: {str(e)}'}