from datetime import date
from app.db import models
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from app import schemas
from app.security import hash_password


def create_account(db: Session, data: schemas.AccountCreate) -> models.UserAccount:
    if db.query(models.UserAccount).filter(func.lower(models.UserAccount.email) == data.email).first():
        raise HTTPException(409, "Account already exists")
    fields = data.model_dump(exclude={"password"})
    account = models.UserAccount(**fields, password_hash=hash_password(data.password))
    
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
            .options(joinedload(models.UserAccount.notifications))
            .all()
        )
    return accounts

def get_account(db: Session, account_id: int) -> models.UserAccount:
    account = (
        db.query(models.UserAccount)
        #.options(joinedload(models.UserAccount.provider))
        .options(joinedload(models.UserAccount.patient))
        .options(joinedload(models.UserAccount.staff))
        .options(joinedload(models.UserAccount.notifications))
        .filter(models.UserAccount.id == account_id)
        .first()
    )
    if not account:
        raise HTTPException(404, "Account not found")
    return account
