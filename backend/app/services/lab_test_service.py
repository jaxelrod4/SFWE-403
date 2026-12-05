from fastapi import HTTPException
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from app import schemas
from app.services.audit_service import identify_resource
from app.db.models import InventoryItem, LabTestDefinition, LabTestMaterial, LabTestRun, LabTestConsumption
from datetime import date



def create_definition(
    db: Session,
    data: schemas.LabTestDefinitionCreate
):
    try:
        for material in data.materials:
            if db.get(InventoryItem, material.inventory_item_id) is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        f"Inventory item "
                        f"{material.inventory_item_id} not found"
                    )
                )

        definition = LabTestDefinition(name=data.name)
        db.add(definition)

        # Obtain the generated ID without committing yet.
        db.flush()

        for material in data.materials:
            db.add(
                LabTestMaterial(
                    test_definition_id=definition.id,
                    inventory_item_id=material.inventory_item_id,
                    quantity=material.quantity
                )
            )

        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(definition)
    return definition

def list_definitions(db: Session):
    statement = (
        select(LabTestDefinition)
        .order_by(LabTestDefinition.id.desc())
    )

    return db.execute(statement).scalars().all()

def create_run(db: Session, data: schemas.LabTestRunCreate):
    try:
        definition = db.get(
            LabTestDefinition,
            data.test_definition_id
        )

        if definition is None:
            raise HTTPException(
                status_code=404,
                detail="Test definition not found"
            )

        run = LabTestRun(
            test_definition_id=definition.id,
            status="pending"
        )

        db.add(run)
        db.flush()
        identify_resource(db, run.id)
        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(run)
    return run


def start_run(db: Session, run_id: int, user_id: int):
    try:
        # Only one request can change this run from pending to started.
        result = db.execute(
            update(LabTestRun)
            .where(
                LabTestRun.id == run_id,
                LabTestRun.status == "pending"
            )
            .values(
                status="started",
                started_by_user_id=user_id,
                started_at=func.now()
            )
            .execution_options(synchronize_session=False)
        )

        if result.rowcount == 0:
            if db.get(LabTestRun, run_id) is None:
                raise HTTPException(
                    status_code=404,
                    detail="Test run not found"
                )

            raise HTTPException(
                status_code=409,
                detail="This test run has already started"
            )

        run = db.get(LabTestRun, run_id)

        materials = db.execute(
            select(LabTestMaterial)
            .where(
                LabTestMaterial.test_definition_id
                == run.test_definition_id
            )
            # Consistent update order reduces deadlock risk.
            .order_by(LabTestMaterial.inventory_item_id)
        ).scalars().all()

        if not materials:
            raise HTTPException(
                status_code=400,
                detail="This test has no material requirements"
            )

        today = date.today()
        for material in materials:
            item = db.get(InventoryItem, material.inventory_item_id)
            if item is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Inventory item {material.inventory_item_id} not found"
                )

            if item.expiration_date is not None and item.expiration_date < today:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Warning: Inventory item {item.id} ({item.name}) expired on "
                        f"{item.expiration_date} and is blocked from use"
                    )
                )
            
            result = db.execute(
                update(InventoryItem)
                .where(
                    InventoryItem.id == material.inventory_item_id,
                    InventoryItem.quantity >= material.quantity
                )
                .values(
                    quantity=InventoryItem.quantity - material.quantity
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount == 0:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Insufficient stock for inventory item "
                        f"{material.inventory_item_id}"
                    )
                )

            db.add(
                LabTestConsumption(
                    test_run_id=run_id,
                    inventory_item_id=material.inventory_item_id,
                    quantity=material.quantity
                )
            )

        # Save the status, all deductions, and all usage records together.
        db.commit()

    except Exception:
        # Undo every deduction and the status change if anything fails.
        db.rollback()
        raise

    db.refresh(run)
    return run

def list_runs(db: Session):
    statement = (
        select(LabTestRun)
        .order_by(LabTestRun.id.desc())
    )

    return db.execute(statement).scalars().all()

def get_run(db: Session, run_id: int):
    run = db.get(LabTestRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Test run not found"
        )

    return run


def list_consumption(db: Session, run_id: int):
    get_run(db, run_id)

    statement = (
        select(LabTestConsumption)
        .where(LabTestConsumption.test_run_id == run_id)
        .order_by(LabTestConsumption.id)
    )

    return db.execute(statement).scalars().all()