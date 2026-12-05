from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app import schemas
from app.services import patient_record_service
from app.security import require_lab_staff, require_manager


router = APIRouter(
    prefix="/api/patient-records",
    tags=["Patient Records"],
    dependencies=[Depends(require_lab_staff)]
)


@router.post("/", response_model=schemas.PatientRecordOut, status_code=201)
def create_patient_record(
    data: schemas.PatientRecordCreate,
    db: Session = Depends(get_db)
):
    return patient_record_service.create_patient_record(db, data)

@router.get("/", response_model=list[schemas.PatientRecordOut])
def list_patient_records(db: Session = Depends(get_db)):
    return patient_record_service.list_patient_records(db)

@router.get("/{record_id}", response_model=schemas.PatientRecordOut)
def get_patient_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    return patient_record_service.get_patient_record(db, record_id)


@router.patch("/{record_id}", response_model=schemas.PatientRecordOut)
def update_patient_record(
    record_id: int,
    data: schemas.PatientRecordUpdate,
    db: Session = Depends(get_db)
):
    return patient_record_service.update_patient_record(db, record_id, data)

@router.delete(
    "/{record_id}",
    status_code=204,
    dependencies=[Depends(require_manager)]
)
def delete_patient_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    patient_record_service.delete_patient_record(db, record_id)