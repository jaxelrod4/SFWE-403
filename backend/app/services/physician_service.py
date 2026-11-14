from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app import schemas
from app.db import models
from app.db.enums import UserRole


def create_physician(db: Session, data: schemas.PhysicianCreate):
    try:
        if data.user_id is not None:
            account = db.get(models.UserAccount, data.user_id)

            if account is None:
                raise HTTPException(404, "Account not found")

            if account.role != UserRole.phyisician:
                raise HTTPException(
                    422,
                    "The linked account must have the physician role"
                )

            existing = (
                db.query(models.Physician)
                .filter(models.Physician.user_id == data.user_id)
                .first()
            )

            if existing is not None:
                raise HTTPException(
                    409,
                    "This account already has a phyisician profile"
                )

        physician = models.Physician(**data.model_dump())

        db.add(physician)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Unable to create phyisician; check the account link"
        )
    except Exception:
        db.rollback()
        raise

    db.refresh(physician)
    return physician


def list_physicians(db: Session):
    return (
        db.query(models.Physician)
        .order_by(models.Physician.name, models.Physician.id)
        .all()
    )