from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import patient_service
from app.security import require_lab_staff

router = APIRouter(prefix="/api/patients", tags=["Patients"], dependencies=[Depends(require_lab_staff)])

@router.post("/", response_model=schemas.PatientOut, status_code=201)
def create_patient(data: schemas.PatientAccountCreate, db: Session = Depends(get_db)):
    return patient_service.create_patient(db, data)

@router.get("/", response_model=list[schemas.PatientOut])
def list_patients(db: Session = Depends(get_db)):
    return patient_service.list_patients(db)

@router.get("/{patient_id}", response_model=schemas.PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return patient_service.get_patient(db, patient_id)

@router.patch("/{patient_id}", response_model=schemas.PatientOut)
def update_patient(patient_id: int, data: schemas.PatientUpdate, db: Session = Depends(get_db)):
    return patient_service.update_patient(db, patient_id, data)

@router.get("/{patient_id}/lab-history", response_model=schemas.PatientLabHistoryOut)
def get_patient_lab_history(patient_id: int, db: Session = Depends(get_db)):
    return patient_service.get_patient_lab_history(db, patient_id)