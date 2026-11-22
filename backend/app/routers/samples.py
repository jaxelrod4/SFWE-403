from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import sample_service
from app.security import require_collector   # see note below

router = APIRouter(prefix="/api/samples", tags=["Samples"])

@router.post("/", response_model=schemas.SampleResponse, status_code=201)
def create_sample(
    data: schemas.SampleCreate,
    db: Session = Depends(get_db),
    user=Depends(require_collector),
):
    return sample_service.create_sample(db, data, user_id=user.id)

@router.post("/{sample_id}/barcode")
def print_barcode(
    sample_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_collector),
):
    png = sample_service.print_barcode(db, sample_id)
    return Response(content=png, media_type="image/png")