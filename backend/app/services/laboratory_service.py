from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app import schemas
from sqlalchemy.exc import IntegrityError


def create_laboratory(db: Session, data: schemas.LaboratoryCreate) -> models.Laboratory:

    if db.query(models.Laboratory).first():
        raise HTTPException(409, "Laboratory information already exists")

    laboratory = models.Laboratory(id=1, **data.model_dump())

    db.add(laboratory)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to create laboratory information")

    db.refresh(laboratory)
    return laboratory


def get_laboratory(db: Session) -> models.Laboratory:

    laboratory = db.query(models.Laboratory).first()

    if not laboratory:
        raise HTTPException(404, "Laboratory information not found")

    return laboratory


def update_laboratory(db: Session, data: schemas.LaboratoryUpdate) -> models.Laboratory:

    laboratory = get_laboratory(db)

    update_data = data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(laboratory, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to update laboratory information")

    db.refresh(laboratory)
    return laboratory
