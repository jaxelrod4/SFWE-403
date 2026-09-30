from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app import schemas

def create_patient(db: Session, data: schemas.PatientCreate) -> models.Patient:
    # Rule: birth date can't be in the future
    if data.date_of_birth > date.today():
        raise HTTPException(400, "Date of birth cannot be in the future")

    # Rule: no duplicate patients with the same email
    if db.query(models.Patient).filter_by(email=data.email).first():
        raise HTTPException(409, "A patient with this email already exists")

    patient = models.Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)          # loads the new id from the database
    return patient

def list_patients(db: Session) -> list[models.Patient]:
    return db.query(models.Patient).all()

def get_patient(db: Session, patient_id: int) -> models.Patient:
    patient = db.get(models.Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    return patient