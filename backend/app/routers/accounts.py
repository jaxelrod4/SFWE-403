from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import account_service
from app.services import auth_service
from app.security import require_manager

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])

#, dependencies=[Depends(require_manager)]
@router.post("/", response_model=schemas.UserAccountOut, status_code=201)
def create_account(data: schemas.AccountCreate, db: Session = Depends(get_db)):
    return account_service.create_account(db, data)

@router.get("/", response_model=list[schemas.UserAccountOut])
def list_accounts(db: Session = Depends(get_db)):
    return account_service.list_accounts(db)

@router.get("/{account_id}", response_model=schemas.UserAccountOut)
def get_account(account_id: int, db: Session = Depends(get_db)):
    return account_service.get_account(db, account_id)


@router.post("/{account_id}/unlock", response_model=schemas.UserAccountSummary)
def unlock_account(account_id: int, db: Session = Depends(get_db)):
    return auth_service.unlock_account(db, account_id)
