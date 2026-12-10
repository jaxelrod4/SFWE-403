# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of simulated checkout and receipt generation.

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.enums import UserRole
from app.db.models import (
    LabTestDefinition, LabTestRun, PhysicianTestOrder, PhysicianTestOrderItem,
    Sample, TestPurchase, TestPurchaseItem, UserAccount,
)
from app.services.audit_service import identify_resource
from app.services.operations_service import as_utc


def purchase_runs(run_ids):
    return (
        select(
            LabTestRun.id, LabTestDefinition.name, Sample.barcode,
            func.coalesce(Sample.patient_id, PhysicianTestOrder.patient_id).label("patient_id"),
        )
        .join(LabTestDefinition, LabTestDefinition.id == LabTestRun.test_definition_id)
        .outerjoin(Sample, Sample.test_run_id == LabTestRun.id)
        .outerjoin(PhysicianTestOrderItem, PhysicianTestOrderItem.test_run_id == LabTestRun.id)
        .outerjoin(PhysicianTestOrder, PhysicianTestOrder.id == PhysicianTestOrderItem.order_id)
        .where(LabTestRun.id.in_(run_ids))
    )


def get_purchase_run(db: Session, run_id: int):
    row = db.execute(purchase_runs([run_id])).one_or_none()
    if row is None:
        raise HTTPException(404, "Test run not found")
    if db.scalar(select(TestPurchaseItem.id).where(TestPurchaseItem.run_id == run_id)) is not None:
        raise HTTPException(409, "This run already has a POS receipt")
    return {"run_id": row.id, "test_name": row.name, "sample_number": row.barcode}


def receipt_data(purchase: TestPurchase):
    return {
        "id": purchase.id,
        "created_at": as_utc(purchase.created_at),
        "method": purchase.method,
        "currency": "USD",
        "total": sum((item.amount for item in purchase.items), Decimal("0.00")),
        "items": purchase.items,
    }


def get_receipt(db: Session, purchase_id: int, user: UserAccount):
    purchase = db.get(TestPurchase, purchase_id)
    if purchase is None or (user.role != UserRole.manager and purchase.recorded_by_user_id != user.id):
        raise HTTPException(404, "Receipt not found")
    return receipt_data(purchase)


def find_retry(db: Session, data, user_id: int):
    purchase = db.scalar(select(TestPurchase).where(TestPurchase.request_id == str(data.request_id)))
    if purchase is None:
        return None
    expected = {item.run_id: item.amount for item in data.items}
    saved = {item.run_id: item.amount for item in purchase.items}
    if (purchase.recorded_by_user_id, purchase.signature_name, purchase.method, saved) != (
        user_id, data.signature_name, data.method, expected
    ):
        raise HTTPException(409, "This checkout identifier was already used")
    return receipt_data(purchase)


def create_purchase(db: Session, data, user_id: int):
    amounts = {item.run_id: item.amount for item in data.items}
    previous = find_retry(db, data, user_id)
    if previous is not None:
        return previous

    # Acquire locks in run ID order for overlapping checkouts.
    run_ids = list(db.scalars(
        select(LabTestRun.id).where(LabTestRun.id.in_(amounts)).order_by(LabTestRun.id).with_for_update()
    ))
    if len(run_ids) != len(amounts):
        raise HTTPException(404, "At least one test run was not found")

    # A concurrent retry might have committed while this request waited for a lock.
    previous = find_retry(db, data, user_id)
    if previous is not None:
        return previous
    if db.scalar(select(TestPurchaseItem.id).where(TestPurchaseItem.run_id.in_(run_ids)).limit(1)) is not None:
        raise HTTPException(409, "At least one run already has a POS receipt")

    runs = {row.id: row for row in db.execute(purchase_runs(run_ids))}
    patients = {row.patient_id for row in runs.values() if row.patient_id is not None}
    if len(patients) > 1:
        raise HTTPException(422, "Choose test runs for one customer")

    purchase = TestPurchase(
        request_id=str(data.request_id), recorded_by_user_id=user_id, method=data.method,
        signature_name=data.signature_name, created_at=datetime.now(timezone.utc),
        items=[
            TestPurchaseItem(
                run_id=run_id, amount=amount, test_name=runs[run_id].name,
                sample_number=runs[run_id].barcode,
            )
            for run_id, amount in amounts.items()
        ],
    )
    try:
        db.add(purchase)
        db.flush()
        identify_resource(db, purchase.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = find_retry(db, data, user_id)
        if previous is not None:
            return previous
        raise HTTPException(409, "Checkout conflicts with a saved purchase")
    return receipt_data(purchase)
