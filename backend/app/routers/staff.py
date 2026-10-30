from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import staff_service
from app.security import require_manager

router = APIRouter(prefix="/api/staff", tags=["Staff"])
#, dependencies=[Depends(require_manager)]

@router.post("/", response_model=schemas.StaffOut, status_code=201)
def create_staff(data: schemas.StaffAccountCreate, db: Session = Depends(get_db)):
    return staff_service.create_staff(db, data)

@router.get("/", response_model=list[schemas.StaffOut])
def list_staff(db: Session = Depends(get_db)):
    return staff_service.list_staff(db)

@router.get("/{staff_id}", response_model=schemas.StaffOut)
def get_staff(staff_id: int, db: Session = Depends(get_db)):
    return staff_service.get_staff(db, staff_id)
