import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")  
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD") 
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USERNAME)

LOG_FILE = os.path.join(os.path.dirname(__file__), "sent_emails.log")

def send_email(to_email: str, subject: str, body: str) -> None:
    """Send email using SMTP"""
    
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("⚠️  SMTP not configured, using demo mode")
        _send_demo_email(to_email, subject, body)
        return
    
    try:
        msg = MIMEMultipart()
        msg['From'] = FROM_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        
        text = msg.as_string()
        server.sendmail(FROM_EMAIL, to_email, text)
        server.quit()
        
        print(f"✅ Email sent successfully to {to_email}")
        
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.utcnow().isoformat()}Z] Email sent to {to_email}: {subject}\n")
            
    except Exception as e:
        print(f"❌ Failed to send email to {to_email}: {str(e)}")
        _send_demo_email(to_email, subject, body)

def _send_demo_email(to_email: str, subject: str, body: str) -> None:
    """Fallback demo emailer"""
    message = f"""
================ EMAIL (demo) ================
To: {to_email}
Subject: {subject}
Time: {datetime.utcnow().isoformat()}Z

{body}
=============================================
"""
    print(message)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")