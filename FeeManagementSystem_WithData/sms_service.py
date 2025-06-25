import os
from twilio.rest import Client
from datetime import datetime

def send_receipt_sms(student_name, mobile_number, receipt_number, total_amount, fee_category, school_name):
    """Send SMS receipt notification to student/parent"""
    
    # Check if Twilio credentials are available
    twilio_account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    twilio_auth_token = os.environ.get("TWILIO_AUTH_TOKEN") 
    twilio_phone_number = os.environ.get("TWILIO_PHONE_NUMBER")
    
    if not all([twilio_account_sid, twilio_auth_token, twilio_phone_number]):
        print("Twilio credentials not configured. SMS not sent.")
        return False
    
    try:
        # Initialize Twilio client
        client = Client(twilio_account_sid, twilio_auth_token)
        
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
        
        # Ensure mobile number is in correct format
        if not mobile_number.startswith('+91'):
            if mobile_number.startswith('91'):
                mobile_number = '+' + mobile_number
            elif mobile_number.startswith('0'):
                mobile_number = '+91' + mobile_number[1:]
            else:
                mobile_number = '+91' + mobile_number
        
        # Send SMS
        message = client.messages.create(
            body=message_text,
            from_=twilio_phone_number,
            to=mobile_number
        )
        
        print(f"SMS sent successfully. SID: {message.sid}")
        return True
        
    except Exception as e:
        print(f"Error sending SMS: {str(e)}")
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