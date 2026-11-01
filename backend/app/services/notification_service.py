import logging
import os
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session
from app.db import models
from app.db.enums import UserRole, NotificationType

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

def create_notification(db: Session, user_id: int, msg: str, notification_type: NotificationType):
    notif = models.Notification(user_id=user_id, msg=msg, notification_type=notification_type)
    db.add(notif)
    return notif

#used to notify all people of a certain role
def notify_role(db: Session, msg: str, notification_type: NotificationType, role: UserRole):
    users = db.query(models.UserAccount).filter(models.UserAccount.role == role).all()
    return [create_notification(db, u.id, msg, notification_type) for u in users]

def get_for_user(db: Session, user_id: int, unread_only: bool = False):
    q = db.query(models.Notification).filter(models.Notification.user_id == user_id)
    if unread_only:
        q = q.filter(models.Notification.is_read.is_(False))
    return q.order_by(models.Notification.created_at.desc()).all()

def mark_as_read(db: Session, user_id: int, notification_id: int):
    notif = db.query(models.Notification).filter_by(id=notification_id, user_id=user_id).first()
    
    if notif:
        notif.is_read = True
        db.commit()
    return notif

