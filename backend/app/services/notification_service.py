import logging
import os
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session
from app.db import models
from app.db.enums import UserRole

logger = logging.getLogger(__name__)


def notify_manager_lockout(db: Session, user: models.UserAccount):
    recipients = [email for (email,) in db.query(models.UserAccount.email).filter_by(role=UserRole.manager).all()]
    host = os.getenv("SMTP_HOST")
    sender = os.getenv("SMTP_FROM")
    if not host or not sender or not recipients:
        logger.error("Lockout email not sent: configure SMTP_HOST, SMTP_FROM and a manager account (account ID %s)", user.id)
        return
    message = EmailMessage()
    message["Subject"] = "CLMS account locked"
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message.set_content(f"Account ID {user.id} was locked after five failed sign-in attempts. A laboratory manager must unlock it.")
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls()
            if os.getenv("SMTP_USER"):
                smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError, KeyError):
        logger.exception("Lockout email delivery failed for account ID %s", user.id)
