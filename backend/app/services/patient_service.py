from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from app import schemas

def create_patient(db: Session, data: schemas.PatientCreate) -> models.Patient:
    
    patient = models.Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)          
    return patient

def list_patients(db: Session) -> list[models.Patient]:
    patients = (
            db.query(models.Patient)
            .options(joinedload(models.Patient.user_account))
            .all()
        )
    return patients

def get_patient(db: Session, patient_id: int) -> models.Patient:
    patient = (
        db.query(models.Patient)
        .options(joinedload(models.Patient.user_account))
        .filter(models.Patient.id == patient_id)
        .first()
    )
    if not patient:
        raise HTTPException(404, "Patient not found")
    return patient