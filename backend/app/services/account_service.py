from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from app import schemas

def create_account(db: Session, data: schemas.AccountCreate) -> models.UserAccount:
    
    account = models.UserAccount(**data.model_dump())
    db.add(account)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account already exists")
    db.refresh(account)          
    return account

def list_accounts(db: Session) -> list[models.UserAccount]:
    accounts = (
            db.query(models.UserAccount)
            .options(joinedload(models.UserAccount.patient))
            .options(joinedload(models.UserAccount.provider))
            .options(joinedload(models.UserAccount.staff))
            .all()
        )
    return accounts

def get_account(db: Session, account_id: int) -> models.UserAccount:
    account = (
        db.query(models.UserAccount)
        .options(joinedload(models.UserAccount.provider))
        .options(joinedload(models.UserAccount.patient))
        .options(joinedload(models.UserAccount.staff))
        .filter(models.UserAccount.id == account_id)
        .first()
    )
    if not account:
        raise HTTPException(404, "Account not found")
    return account