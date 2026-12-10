import hashlib
from datetime import datetime, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import models
from app.db.database import get_db
from app.db.enums import UserRole

MAX_LOGIN_ATTEMPTS = 5
SESSION_SECONDS = 1800
bearer = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, password_hash: str) -> bool:
    if len(password.encode("utf-8")) > 72:
        return False
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> models.LoginSession:
    unauthorized = HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    session = db.query(models.LoginSession).filter_by(token_hash=token_digest(credentials.credentials)).first()
    if session is None:
        raise unauthorized
    expires_at = session.expires_at
    if expires_at.tzinfo is None:  # SQLite test databases return naive timestamps.
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise unauthorized
    if (session.user_account.failed_login_attempts or 0) >= MAX_LOGIN_ATTEMPTS:
        raise unauthorized
    if "audit_event" in db.info:
        db.info["audit_actor"] = session.user_account.id
    return session


def get_current_user(session: models.LoginSession = Depends(get_current_session)) -> models.UserAccount:
    return session.user_account


# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft the session and role checks.
def require_roles(*roles: UserRole):
    def authorize(user: models.UserAccount = Depends(get_current_user)) -> models.UserAccount:
        if user.password_change_required:
            raise HTTPException(403, "Change your password before accessing the system")
        if user.role not in roles:
            raise HTTPException(403, "You do not have permission to perform this action")
        return user
    return authorize


require_manager = require_roles(UserRole.manager)
require_lab_staff = require_roles(UserRole.manager, UserRole.collector, UserRole.technician, UserRole.cashier)

require_order_entry = require_roles(
    UserRole.manager,
    UserRole.collector,
    UserRole.technician
)

require_collector = require_roles(UserRole.collector)
