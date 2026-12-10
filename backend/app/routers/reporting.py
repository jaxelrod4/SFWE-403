# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the financial, inventory, audit, and activity routes.

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.enums import UserRole
from app.security import require_lab_staff, require_manager, require_roles
from app.services import reporting_service

router = APIRouter(prefix="/api/reports", tags=["Reporting and Audit"])
manager_only = [Depends(require_manager)]
require_payment_entry = require_roles(UserRole.manager, UserRole.cashier)
Period = Annotated[tuple[datetime, datetime], Depends(reporting_service.utc_period)]
Database = Annotated[Session, Depends(get_db)]


class PaymentEntry(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: Literal["cash", "debit", "credit"]
    paid_at: AwareDatetime


@router.put("/payments/{run_id}", status_code=204)
def record_payment(
    run_id: Annotated[int, Path(gt=0)], data: PaymentEntry, db: Database,
    user=Depends(require_payment_entry),
):
    reporting_service.record_payment(db, run_id, data.amount, data.method, data.paid_at, user.id)


@router.get("/financial", dependencies=manager_only)
def financial_report(period: Period, db: Database):
    return reporting_service.financial_report(db, *period)


@router.get("/inventory", dependencies=manager_only)
def inventory_report(period: Period, db: Database):
    return reporting_service.inventory_report(db, *period)


@router.get("/audit", dependencies=manager_only)
def audit_report(period: Period, db: Database, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200)):
    return reporting_service.audit_report(db, *period, offset, limit)


@router.get("/test-activity", dependencies=[Depends(require_lab_staff)])
def test_activity(period: Period, db: Database):
    return reporting_service.test_activity(db, *period)
