from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import staff_service

router = APIRouter(prefix="/api/staff", tags=["Staff"])