import smtplib
from email.message import EmailMessage

def send_email(sender_email, sender_name, recipient_email, subject, message_body):
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = f"{sender_name} <{sender_email}>"
    msg['To'] = recipient_email
    msg.set_content(message_body)

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login('healthcarecostpredictor@gmail.com', 'wkpsekltojuvddyb')  # <-- Replace this
            smtp.send_message(msg)
            print("✅ Email sent successfully.")
    except Exception as e:
        print("❌ Error sending email:", e)
if __name__ == "__main__":
    send_email(
        sender_email='healthcarecostpredictor@gmail.com',  # Your Gmail address
        sender_name='HealthCare App',
        recipient_email='sreejasane24@gmail.com',            # Your own email for testing
        subject='Test Email',
        message_body='This is a test email from your Python app.'
    )
