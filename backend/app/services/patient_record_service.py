from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone

from app.db import models
from app import schemas
from app.services.audit_service import identify_resource


def create_patient_record(
    db: Session,
    data: schemas.PatientRecordCreate
) -> models.PatientRecord:

    patient = db.query(models.Patient).filter(
        models.Patient.id == data.patient_id
    ).first()

    if not patient:
        raise HTTPException(404, "Patient not found")

    if data.physician_id is not None:
        physician = db.get(models.Physician, data.physician_id)

        if physician is None:
            raise HTTPException(404, "Physician not found")

    record_data = data.model_dump()

    if record_data["insurance_provider"] is None:
        record_data["insurance_provider"] = patient.insurance_provider

    if record_data["insurance_policy"] is None:
        record_data["insurance_policy"] = patient.insurance_policy

    record = models.PatientRecord(**record_data)

    db.add(record)

    try:
        db.flush()
        identify_resource(db, record.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to create patient record")

    db.refresh(record)
    return record

def list_patient_records(db: Session) -> list[models.PatientRecord]:
    return (
        db.query(models.PatientRecord)
        .filter(models.PatientRecord.is_deleted.is_(False))
        .order_by(models.PatientRecord.id.desc())
        .all()
    )

def get_patient_record(db: Session, record_id: int) -> models.PatientRecord:
    record = (
        db.query(models.PatientRecord)
        .filter(
            models.PatientRecord.id == record_id,
            models.PatientRecord.is_deleted.is_(False)
        )
        .first()
    )

    if not record:
        raise HTTPException(404, "Patient record not found")

    return record


def update_patient_record(
    db: Session,
    record_id: int,
    data: schemas.PatientRecordUpdate
) -> models.PatientRecord:

    record = get_patient_record(db, record_id)

    update_data = data.model_dump(exclude_unset=True)

    physician_id = update_data.get("physician_id")

    if physician_id is not None:
        physician = db.get(models.Physician, physician_id)

        if physician is None:
            raise HTTPException(404, "Physician not found")

    for field, value in update_data.items():
        setattr(record, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to update patient record")

    db.refresh(record)
    return record

def delete_patient_record(db: Session, record_id: int) -> None:
    record = get_patient_record(db, record_id)

    record.is_deleted = True
    record.deleted_at = datetime.now(timezone.utc)

    db.commit()