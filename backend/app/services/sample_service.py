from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from io import BytesIO
import barcode
from barcode.writer import ImageWriter

from app import schemas
from app.services.audit_service import identify_resource
from app.db.models import Sample, Patient, LabTestRun, PhysicianTestOrder, PhysicianTestOrderItem


def create_sample(db: Session, data: schemas.SampleCreate, user_id: int):
    try:
        if db.get(Patient, data.patient_id) is None:
            raise HTTPException(status_code=404, detail="Patient not found")

        if data.test_run_id is not None:
            if db.get(LabTestRun, data.test_run_id) is None:
                raise HTTPException(status_code=404, detail="Test run not found")

            # The run must belong to an order for this same patient.
            order_patient_id = db.execute(
                select(PhysicianTestOrder.patient_id)
                .join(PhysicianTestOrderItem, PhysicianTestOrderItem.order_id == PhysicianTestOrder.id)
                .where(PhysicianTestOrderItem.test_run_id == data.test_run_id)
            ).scalar_one_or_none()
            if order_patient_id is not None and order_patient_id != data.patient_id:
                raise HTTPException(status_code=400, detail="This test run belongs to a different patient")

            existing = db.execute(
                select(Sample.id).where(Sample.test_run_id == data.test_run_id)
            ).first()
            if existing:
                raise HTTPException(status_code=409, detail="A sample was already collected for this test run")

        sample = Sample(
            patient_id=data.patient_id,
            test_run_id=data.test_run_id,
            sample_type=data.sample_type,
            amount=data.amount,
            units=data.units,
            collected_by_user_id=user_id,
        )
        db.add(sample)
        db.flush()                              # INSERT runs, sample.id now exists

        identify_resource(db, sample.id)
        sample.barcode = f"S{sample.id:06d}"    # e.g. S000042
        db.commit()                             # saves the row and the barcode together

    except Exception:
        db.rollback()
        raise

    db.refresh(sample)
    return sample


def print_barcode(db: Session, sample_id: int) -> bytes:
    try:
        # Flip barcode_printed from False to True in one step, so two clicks can't both print.
        row = db.execute(
            update(Sample)
            .where(Sample.id == sample_id, Sample.barcode_printed == False)
            .values(barcode_printed=True)
            .returning(Sample.barcode)
            .execution_options(synchronize_session=False)
        ).first()

        if row is None:
            if db.get(Sample, sample_id) is None:
                raise HTTPException(status_code=404, detail="Sample not found")
            raise HTTPException(status_code=409, detail="This barcode has already been printed")

        buf = BytesIO()
        barcode.get("code128", row.barcode, writer=ImageWriter()).write(buf)

        db.commit()          # only mark it printed once the image was actually made
    except Exception:
        db.rollback()
        raise

    return buf.getvalue()