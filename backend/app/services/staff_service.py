import secrets
from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from app import schemas
from app.security import hash_password

def create_staff(db: Session, data: schemas.StaffAccountCreate):
    if db.query(models.UserAccount).filter_by(email=data.user_account.email).first():
        raise HTTPException(409, "An account with this email already exists")
    
    
    
    user = models.UserAccount(
        email = data.user_account.email,
        role = data.user_account.role,
        password_hash = hash_password(data.user_account.password)
    )

    staff = models.Staff(
        name = data.name,
        date_of_birth = data.date_of_birth,
        phone_number = data.phone_number,
        user_account = user
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)          
    return staff

def list_staff(db: Session) -> list[models.Staff]:
    staff = (
            db.query(models.Staff)
            .options(joinedload(models.Staff.user_account))
            .all()
        )
    return staff

def get_staff(db: Session, staff_id: int) -> models.Staff:
    staff = (
        db.query(models.Staff)
        .options(joinedload(models.Staff.user_account))
        .filter(models.Staff.id == staff_id)
        .first()
    )
    if not staff:
        raise HTTPException(404, "Staff not found")
    return staff