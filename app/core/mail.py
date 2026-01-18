import os
# from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType # Disabled
from pydantic import EmailStr
from typing import List

# Mocking email service as requested
class FastMail:
    def __init__(self, config):
        pass
    async def send_message(self, message, template_name):
        print(f"Email service is disabled. Would send to {message.recipients}")

class MessageSchema:
    def __init__(self, subject, recipients, template_body, subtype):
        self.recipients = recipients

class ConnectionConfig:
    pass

class MessageType:
    html = "html"

conf = ConnectionConfig()

async def send_reset_email(email_to: str, token: str):
    print(f"Reset email disabled. Token: {token}")

