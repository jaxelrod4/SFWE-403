# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the sign-in and account recovery code.

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import models
from app.services.audit_service import identify_login
from app.security import MAX_LOGIN_ATTEMPTS, SESSION_SECONDS, hash_password, token_digest, verify_password
from app.services.notification_service import notify_manager_lockout

# Spend the same bcrypt work when the email does not exist.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


def login(db: Session, email: str, password: str) -> dict:
    user = (
        db.query(models.UserAccount)
        .filter(func.lower(models.UserAccount.email) == email.strip().lower())
        .with_for_update()
        .first()
    )
    invalid = HTTPException(401, "Invalid credentials or account locked", headers={"WWW-Authenticate": "Bearer"})
    valid = verify_password(password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if user is None or (user.failed_login_attempts or 0) >= MAX_LOGIN_ATTEMPTS:
        identify_login(db, None, accepted=False)
        if "audit_event" in db.info:
            db.commit()
        else:
            db.rollback()
        raise invalid
    if not valid:
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        locked = user.failed_login_attempts == MAX_LOGIN_ATTEMPTS
        if locked:
            db.query(models.LoginSession).filter_by(user_id=user.id).delete()
        identify_login(db, user.id, accepted=False)
        db.commit()
        if locked:
            notify_manager_lockout(db, user)
        raise invalid

    user.failed_login_attempts = 0
    token = secrets.token_urlsafe(32)
    db.add(models.LoginSession(
        token_hash=token_digest(token), user_id=user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=SESSION_SECONDS),
    ))
    identify_login(db, user.id, accepted=True)
    db.commit()
    return {
        "access_token": token, "token_type": "bearer", "expires_in": SESSION_SECONDS,
        "password_change_required": user.password_change_required,
    }


def change_password(db: Session, user: models.UserAccount, current_password: str, password: str):
    user = db.query(models.UserAccount).filter_by(id=user.id).populate_existing().with_for_update().one()
    if (user.failed_login_attempts or 0) >= MAX_LOGIN_ATTEMPTS:
        raise HTTPException(401, "Invalid credentials or account locked")
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(401, "Current password is incorrect")
    if verify_password(password, user.password_hash):
        raise HTTPException(422, "Choose a different password")
    user.password_hash = hash_password(password)
    user.password_change_required = False
    db.query(models.LoginSession).filter_by(user_id=user.id).delete()
    db.commit()


def unlock_account(db: Session, account_id: int):
    user = db.query(models.UserAccount).filter_by(id=account_id).with_for_update().first()
    if user is None:
        raise HTTPException(404, "Account not found")
    user.failed_login_attempts = 0
    db.query(models.LoginSession).filter_by(user_id=user.id).delete()
    db.commit()
    return user
