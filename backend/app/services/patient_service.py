from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from app import schemas
from app.security import hash_password
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

def create_patient(db: Session, data: schemas.PatientAccountCreate) -> models.Patient:
    
    patient = models.Patient(**data.model_dump(exclude={"user_account"}))
    if data.user_account is not None:
        if db.query(models.UserAccount).filter(func.lower(models.UserAccount.email) == data.user_account.email).first():
            raise HTTPException(409, "An account with this email already exists")
        patient.user_account = models.UserAccount(
            email=data.user_account.email,
            role=data.user_account.role,
            password_hash=hash_password(data.user_account.password),
        )
        if patient.email is None:
            patient.email = data.user_account.email
    db.add(patient)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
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
