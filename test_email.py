
import os
import smtplib
from dotenv import load_dotenv
from email.message import EmailMessage

load_dotenv("driveguard_secrets.env")

sender = os.getenv("SMTP_EMAIL")
password = os.getenv("SMTP_APP_PASSWORD", "").replace(" ", "")
receiver = os.getenv("MANAGER_EMAIL")

if not sender or not password or not receiver:
    raise ValueError("Check email settings")

msg = EmailMessage()
msg["Subject"] = "DriveGuard AI - Test Alert"
msg["From"] = sender
msg["To"] = receiver

msg.set_content("""
Hello Transport Manager,

This is a test notification from DriveGuard AI.

The Gmail notification system is working successfully.

Regards,
DriveGuard AI
""")

try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)

    print("SUCCESS: Test email sent!")

except Exception as e:
    print("EMAIL FAILED:", type(e).__name__, str(e))
