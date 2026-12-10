# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the payment and report calculations.

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import (
    AuditEvent, InventoryItem, InventoryTransaction, LabTestConsumption, LabTestDefinition,
    LabTestRun, OperationalRunResult, Patient, PatientRecord, PhysicianTestOrder,
    PhysicianTestOrderItem, Sample, Staff, TestPayment, UserAccount,
)
from app.services.audit_service import identify_resource
from app.services.operations_service import as_utc


def utc_period(start: date, end: date):
    if start > end or end == date.max:
        raise HTTPException(422, "Enter a valid date range with start on or before end")
    # The exclusive next-day boundary keeps the selected end date inclusive.
    return datetime.combine(start, time.min, timezone.utc), datetime.combine(end + timedelta(days=1), time.min, timezone.utc)


def in_period(column, since, until):
    return and_(column >= since, column < until)


def record_payment(db: Session, run_id: int, amount: Decimal, method: str, paid_at: datetime, user_id: int):
    run = db.scalar(select(LabTestRun).where(LabTestRun.id == run_id).with_for_update())
    if run is None:
        raise HTTPException(404, "Test run not found")
    paid_at = as_utc(paid_at)
    if paid_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Payment time cannot be in the future")
    payment = db.scalar(select(TestPayment).where(TestPayment.run_id == run_id))
    if payment is not None:
        if (payment.amount, payment.method, as_utc(payment.paid_at)) == (amount, method, paid_at):
            return
        raise HTTPException(409, "A payment is already recorded for this run")
    payment = TestPayment(run_id=run_id, amount=amount, method=method, paid_at=paid_at, recorded_by_user_id=user_id)
    db.add(payment)
    db.flush()
    identify_resource(db, run_id)
    db.commit()


def financial_report(db: Session, since: datetime, until: datetime):
    methods = db.execute(
        select(TestPayment.method, func.count(TestPayment.id), func.sum(TestPayment.amount))
        .where(in_period(TestPayment.paid_at, since, until))
        .group_by(TestPayment.method)
        .order_by(TestPayment.method)
    ).all()
    count = sum(row[1] for row in methods)
    gross = sum((row[2] for row in methods), Decimal("0"))
    return {
        "currency": "USD", "payment_count": count, "gross_receipts": format(gross, ".2f"),
        "average_payment": format(gross / count, ".2f") if count else None,
        "by_method": [{"method": method, "count": n, "total": format(total, ".2f")} for method, n, total in methods],
    }


def inventory_report(db: Session, since: datetime, until: datetime):
    changes = defaultdict(dict)
    for item_id, kind, total in db.execute(
        select(InventoryTransaction.inventory_item_id, InventoryTransaction.transaction_type, func.sum(InventoryTransaction.quantity))
        .where(in_period(InventoryTransaction.created_at, since, until))
        .group_by(InventoryTransaction.inventory_item_id, InventoryTransaction.transaction_type)
    ):
        changes[item_id][kind] = total
    usage = db.execute(
        select(LabTestConsumption.inventory_item_id, func.sum(LabTestConsumption.quantity))
        .where(in_period(LabTestConsumption.created_at, since, until))
        .group_by(LabTestConsumption.inventory_item_id)
    )
    consumed = {item_id: quantity for item_id, quantity in usage}
    rows = []
    for item in db.scalars(select(InventoryItem).order_by(InventoryItem.name, InventoryItem.id)):
        received = changes[item.id].get("received", Decimal(0))
        removed = changes[item.id].get("removed", Decimal(0))
        used = consumed.get(item.id, Decimal(0))
        rows.append({
            "item_id": item.id, "name": item.name, "unit": item.unit,
            "received": received, "removed": removed, "consumed": used, "net_recorded": received - removed - used,
            "current_quantity": item.quantity, "expiration_date": item.expiration_date,
        })
    return {"items": rows}


def audit_report(db: Session, since: datetime, until: datetime, offset: int, limit: int):
    items = db.scalars(
        select(AuditEvent).where(in_period(AuditEvent.occurred_at, since, until))
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc()).offset(offset).limit(limit + 1)
    ).all()
    return {
        "events": [{
            "id": event.id, "occurred_at": as_utc(event.occurred_at), "actor_id": event.actor_id,
            "action": event.action, "method": event.method, "route": event.route, "resource_id": event.resource_id,
        } for event in items[:limit]],
        "next_offset": offset + limit if len(items) > limit else None,
    }


def test_activity(db: Session, since: datetime, until: datetime):
    # Keep pending runs visible even when a specimen or result has yet to be linked.
    run_created = aliased(AuditEvent)
    collector = aliased(UserAccount)
    order = aliased(PhysicianTestOrder)
    runs = db.execute(
        select(LabTestRun, LabTestDefinition.name, Sample, Patient.name, Staff.name, collector.email,
               OperationalRunResult, func.coalesce(order.created_at, run_created.occurred_at))
        .join(LabTestDefinition, LabTestDefinition.id == LabTestRun.test_definition_id)
        .outerjoin(Sample, Sample.test_run_id == LabTestRun.id)
        .outerjoin(PhysicianTestOrderItem, PhysicianTestOrderItem.test_run_id == LabTestRun.id)
        .outerjoin(order, order.id == PhysicianTestOrderItem.order_id)
        .outerjoin(Patient, Patient.id == func.coalesce(Sample.patient_id, order.patient_id))
        .outerjoin(collector, collector.id == Sample.collected_by_user_id)
        .outerjoin(Staff, Staff.user_id == Sample.collected_by_user_id)
        .outerjoin(OperationalRunResult, OperationalRunResult.run_id == LabTestRun.id)
        .outerjoin(run_created, and_(run_created.resource_id == LabTestRun.id,
                                    run_created.route == "/api/lab-tests/runs", run_created.action == "create_run"))
        .where(or_(
            in_period(run_created.occurred_at, since, until), in_period(order.created_at, since, until),
            in_period(Sample.collected_at, since, until), in_period(LabTestRun.started_at, since, until),
            in_period(OperationalRunResult.received_at, since, until),
        ))
        .order_by(LabTestRun.id.desc())
    )
    rows = [{
        "run_id": run.id, "test_name": test_name, "patient_name": patient_name,
        "sample_number": (sample.barcode or str(sample.id)) if sample else None,
        "collector": staff_name or email, "collected_at": as_utc(sample.collected_at) if sample else None,
        "created_at": as_utc(created_at) if created_at else None,
        "started_at": as_utc(run.started_at) if run.started_at else None,
        "machine_id": result.machine_id if result else None,
        "received_at": as_utc(result.received_at) if result else None,
    } for run, test_name, sample, patient_name, staff_name, email, result, created_at in runs]
    unlinked_samples = db.execute(
        select(Sample, Patient.name, Staff.name, UserAccount.email)
        .join(Patient, Patient.id == Sample.patient_id)
        .join(UserAccount, UserAccount.id == Sample.collected_by_user_id)
        .outerjoin(Staff, Staff.user_id == Sample.collected_by_user_id)
        .where(Sample.test_run_id.is_(None), in_period(Sample.collected_at, since, until))
        .order_by(Sample.id.desc())
    )
    for sample, patient, staff_name, email in unlinked_samples:
        rows.append({
            "run_id": None, "test_name": None, "patient_name": patient, "sample_number": sample.barcode or str(sample.id),
            "collector": staff_name or email, "collected_at": as_utc(sample.collected_at),
            "created_at": None, "started_at": None, "machine_id": None, "received_at": None,
        })
    records = db.execute(
        select(AuditEvent, PatientRecord, Patient.name)
        .join(PatientRecord, PatientRecord.id == AuditEvent.resource_id)
        .join(Patient, Patient.id == PatientRecord.patient_id)
        .where(AuditEvent.route.in_(("/api/patient-records/", "/api/patient-records/{record_id}")),
               in_period(AuditEvent.occurred_at, since, until))
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
    )
    return {"runs": rows, "record_events": [{
        "record_id": record.id, "test_name": record.test_type, "patient_name": patient,
        "action": event.action, "occurred_at": as_utc(event.occurred_at), "actor_id": event.actor_id,
    } for event, record, patient in records]}
