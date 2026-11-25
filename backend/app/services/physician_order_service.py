from fastapi import HTTPException
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError
from app.db import models
from app import schemas
from app.services.audit_service import identify_resource

def create_order(
    db: Session,
    data: schemas.PhysicianTestOrderCreate,
    user_id: int
):
    try:
        patient = db.get(models.Patient, data.patient_id)
        if patient is None:
            raise HTTPException(404, "Patient not found")

        physician = db.get(models.Physician, data.physician_id)

        if physician is None:
            raise HTTPException(404, "Physician not found")

        definitions = (
            db.query(models.LabTestDefinition)
            .filter(
                models.LabTestDefinition.id.in_(
                    data.test_definition_ids
                )
            )
            .all()
        )

        found_ids = {definition.id for definition in definitions}
        missing_ids = set(data.test_definition_ids) - found_ids

        if missing_ids:
            raise HTTPException(
                404,
                f"Test definitions not found: {sorted(missing_ids)}"
            )

        order = models.PhysicianTestOrder(
            patient_id=data.patient_id,
            physician_id=data.physician_id,
            entered_by_user_id=user_id,
            source="telephone",
            notes=data.notes
        )

        db.add(order)
        db.flush()

        for definition_id in data.test_definition_ids:
            run = models.LabTestRun(
                test_definition_id=definition_id,
                status="pending"
            )
            db.add(run)
            db.flush()

            db.add(
                models.PhysicianTestOrderItem(
                    order_id=order.id,
                    test_definition_id=definition_id,
                    test_run_id=run.id
                )
            )

        order_id = order.id
        identify_resource(db, order_id)

        # Save the order, its items, and all pending runs together.
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        diagnostic = getattr(exc.orig, "diag", None)
        message = getattr(
            diagnostic,
            "message_primary",
            "Database constraint error"
        )
        print("Order database error:", message, flush=True)

        raise HTTPException(409, "Unable to create test order")
    except Exception:
        db.rollback()
        raise

    return get_order(db, order_id)


def get_order(db: Session, order_id: int):
    order = (
        db.query(models.PhysicianTestOrder)
        .options(selectinload(models.PhysicianTestOrder.items))
        .filter(models.PhysicianTestOrder.id == order_id)
        .first()
    )

    if order is None:
        raise HTTPException(404, "Test order not found")

    return order


def list_orders(db: Session, patient_id: int | None = None):
    query = (
        db.query(models.PhysicianTestOrder)
        .options(selectinload(models.PhysicianTestOrder.items))
    )

    if patient_id is not None:
        query = query.filter(
            models.PhysicianTestOrder.patient_id == patient_id
        )

    return query.order_by(
        models.PhysicianTestOrder.created_at.desc(),
        models.PhysicianTestOrder.id.desc()
    ).all()