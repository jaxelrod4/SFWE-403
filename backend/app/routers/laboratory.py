from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import laboratory_service
from app.security import require_manager

router = APIRouter(prefix="/api/laboratory", tags=["Laboratory"], dependencies=[Depends(require_manager)])


@router.post("/", response_model=schemas.LaboratoryOut, status_code=201)
def create_laboratory(data: schemas.LaboratoryCreate, db: Session = Depends(get_db)):
    return laboratory_service.create_laboratory(db, data)


@router.get("/", response_model=schemas.LaboratoryOut)
def get_laboratory(db: Session = Depends(get_db)):
    return laboratory_service.get_laboratory(db)


@router.patch("/", response_model=schemas.LaboratoryOut)
def update_laboratory(data: schemas.LaboratoryUpdate, db: Session = Depends(get_db)):
    return laboratory_service.update_laboratory(db, data)