# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the transaction audit code.

from fastapi import Depends, Request
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import AuditEvent


def prepare_audit(request: Request, db: Session = Depends(get_db)):
    """Stage at most one audit event for a write API call."""
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        yield
        return
    route = request.scope["route"]
    resource_id = next((int(value) for value in request.path_params.values() if str(value).isdigit()), None)
    db.info["audit_event"] = {
        "action": route.name, "method": request.method, "route": route.path, "resource_id": resource_id,
    }
    try:
        yield
    finally:
        db.info.pop("audit_event", None)
        db.info.pop("audit_actor", None)


def identify_resource(db: Session, resource_id: int):
    pending = db.info.get("audit_event")
    if pending:
        pending["resource_id"] = resource_id


def identify_login(db: Session, actor_id: int | None, accepted: bool):
    pending = db.info.get("audit_event")
    if pending:
        db.info["audit_actor"] = actor_id
        pending["action"] = "login" if accepted else "login_rejected"


@event.listens_for(Session, "before_commit")
def save_audit_event(db: Session):
    # Save the audit row in the same transaction as the change it describes.
    pending = db.info.pop("audit_event", None)
    if pending:
        db.add(AuditEvent(**pending, actor_id=db.info.get("audit_actor")))
