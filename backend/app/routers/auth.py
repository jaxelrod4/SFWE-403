from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app import schemas
from app.db import models
from app.db.database import get_db
from app.security import get_current_session, get_current_user
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=schemas.LoginResponse)
def login(data: schemas.LoginRequest, response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return auth_service.login(db, data.email, data.password)


@router.get("/me", response_model=schemas.UserAccountSummary)
def current_user(user: models.UserAccount = Depends(get_current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(session: models.LoginSession = Depends(get_current_session), db: Session = Depends(get_db)):
    db.delete(session)
    db.commit()


@router.post("/change-password", status_code=204)
def change_password(
    data: schemas.PasswordChange,
    user: models.UserAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.change_password(db, user, data.current_password, data.password)
