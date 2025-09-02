# Email Configuration for Zoho Mail Integration
# info@ssmportal.net professional email setup

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

class ZohoEmailService:
    """
    Professional email service using Zoho Mail for SSM Portal
    Handles all automated emails from info@ssmportal.net
    """
    
    def __init__(self):
        # Zoho Mail SMTP Configuration
        self.smtp_server = "smtp.zoho.in"
        self.smtp_port = 465  # SSL port
        self.email_address = "info@ssmportal.net"
        self.email_password = os.environ.get('ZOHO_EMAIL_PASSWORD', '')
        
        # Email signatures and templates
        self.signature = self._get_email_signature()
        
    def _get_email_signature(self):
        """Professional email signature for SSM Portal"""
        return """
--
संस्कृति संवर्धन मंडळ (Sanskruti Samvardhan Mandal)
Shri Chhatrapati Shivaji Highschool & Jr. College Sagroli

📧 info@ssmportal.net
🌐 https://ssmportal.net
📚 Educational Excellence Since Foundation

Software by CVR Lab SSM - Shitalkumar Joshi
"""

    def send_email(self, to_email, subject, body, is_html=False, attachments=None):
        """
        Send email using Zoho Mail SMTP
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether body is HTML format
            attachments: List of file paths to attach
        
        Returns:
            bool: True if email sent successfully
        """
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = f"SSM Portal <{self.email_address}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            body_with_signature = body + self.signature
            if is_html:
                msg.attach(MIMEText(body_with_signature, 'html', 'utf-8'))
            else:
                msg.attach(MIMEText(body_with_signature, 'plain', 'utf-8'))
            
            # Add attachments if any
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, "rb") as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename= {os.path.basename(file_path)}'
                            )
                            msg.attach(part)
            
            # Connect to Zoho SMTP server
            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as server:
                server.login(self.email_address, self.email_password)
                server.send_message(msg)
                
            print(f"✅ Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Email sending failed: {str(e)}")
            return False
    
    def send_fee_receipt_email(self, student_name, receipt_number, amount, to_email):
        """Send fee payment confirmation email"""
        subject = f"Fee Payment Receipt - {receipt_number}"
        body = f"""
नमस्कार {student_name},

तुमची फी payment successfully प्राप्त झाली आहे.

📄 Receipt Number: {receipt_number}
💰 Amount: ₹{amount}
📅 Date: {self._get_current_date()}

Receipt PDF attachment मध्ये दिला आहे.

धन्यवाद!
"""
        return self.send_email(to_email, subject, body)
    
    def send_student_registration_email(self, student_name, class_assigned, to_email):
        """Send student registration confirmation"""
        subject = "Student Registration Confirmation"
        body = f"""
नमस्कार,

{student_name} चे registration successfully complete झाले आहे.

📚 Assigned Class: {class_assigned}
📅 Registration Date: {self._get_current_date()}

Student login credentials email मध्ये पाठवले जातील.

SSM Portal मध्ये स्वागत आहे!
"""
        return self.send_email(to_email, subject, body)
    
    def send_report_notification_email(self, teacher_name, report_type, class_name, to_email):
        """Send report generation notification"""
        subject = f"Report Generated - {report_type}"
        body = f"""
नमस्कार {teacher_name},

तुमचा {report_type} report successfully generate झाला आहे.

📊 Report Type: {report_type}
🏫 Class: {class_name}
📅 Generated on: {self._get_current_date()}

Report PDF download करण्यासाठी portal मध्ये login करा.
"""
        return self.send_email(to_email, subject, body)
    
    def send_contact_form_email(self, name, email, phone, message):
        """Send contact form submission to admin"""
        subject = f"New Contact Form Submission - {name}"
        body = f"""
नवा contact form submission प्राप्त झाला:

👤 Name: {name}
📧 Email: {email}
📱 Phone: {phone}

💬 Message:
{message}

📅 Submitted on: {self._get_current_date()}
"""
        return self.send_email("admin@ssmportal.net", subject, body)
    
    def send_system_alert_email(self, alert_type, message):
        """Send system alerts to admin"""
        subject = f"System Alert - {alert_type}"
        body = f"""
⚠️ System Alert:

Alert Type: {alert_type}
Time: {self._get_current_datetime()}

Details:
{message}

Please check the system immediately.
"""
        return self.send_email("admin@ssmportal.net", subject, body)
    
    def _get_current_date(self):
        """Get current date in Indian format"""
        from datetime import datetime
        return datetime.now().strftime("%d/%m/%Y")
    
    def _get_current_datetime(self):
        """Get current datetime in Indian format"""
        from datetime import datetime
        return datetime.now().strftime("%d/%m/%Y %I:%M %p")

# Email Templates
class EmailTemplates:
    """Pre-defined email templates for common use cases"""
    
    @staticmethod
    def welcome_email(student_name):
        return f"""
<html>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
    <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px;">
        <h2 style="color: #2c3e50; text-align: center;">
            🎓 स्वागत आहे SSM Portal मध्ये!
        </h2>
        
        <p>प्रिय {student_name},</p>
        
        <p>तुमचे SSM Portal मध्ये registration successfully complete झाले आहे!</p>
        
        <div style="background-color: #e8f6f3; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <h3 style="color: #27ae60; margin-top: 0;">📚 तुम्हाला आता access आहे:</h3>
            <ul>
                <li>Student Dashboard</li>
                <li>Marks & Results</li>
                <li>Fee Payment</li>
                <li>Reports Download</li>
                <li>Notifications</li>
            </ul>
        </div>
        
        <p style="text-align: center; margin: 30px 0;">
            <a href="https://ssmportal.net" style="background-color: #3498db; color: white; padding: 12px 25px; text-decoration: none; border-radius: 5px; display: inline-block;">
                Portal मध्ये Login करा
            </a>
        </p>
        
        <hr style="border: none; border-top: 1px solid #ecf0f1; margin: 30px 0;">
        
        <div style="text-align: center; color: #7f8c8d; font-size: 14px;">
            <p>संस्कृति संवर्धन मंडळ<br>
            Shri Chhatrapati Shivaji Highschool & Jr. College Sagroli</p>
            <p>📧 info@ssmportal.net | 🌐 ssmportal.net</p>
        </div>
    </div>
</body>
</html>"""

# Quick Setup Functions
def setup_zoho_email_service():
    """Initialize Zoho email service"""
    return ZohoEmailService()

def test_email_connection():
    """Test email connection with Zoho"""
    try:
        email_service = ZohoEmailService()
        test_result = email_service.send_email(
            to_email="admin@ssmportal.net",
            subject="Test Email - Zoho Setup Complete",
            body="✅ Zoho Mail configuration test successful!\n\nEmail service is now ready for use."
        )
        return test_result
    except Exception as e:
        print(f"❌ Email test failed: {str(e)}")
        return False

# Usage Examples:
"""
# Initialize email service
email_service = setup_zoho_email_service()

# Send fee receipt
email_service.send_fee_receipt_email(
    student_name="राहुल शर्मा",
    receipt_number="SSM001",
    amount="2500",
    to_email="parent@example.com"
)

# Send system alert
email_service.send_system_alert_email(
    alert_type="Database Backup",
    message="Daily backup completed successfully"
)
"""