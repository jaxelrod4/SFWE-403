from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas
from app.db.database import get_db
from app.security import require_manager, require_order_entry
from app.services import physician_service


router = APIRouter(
    prefix="/api/physicians",
    tags=["Physicians"]
)


@router.post(
    "/",
    response_model=schemas.PhysicianResponse,
    status_code=201,
    dependencies=[Depends(require_manager)]
)
def create_physician(
    data: schemas.PhysicianCreate,
    db: Session = Depends(get_db)
):
    return physician_service.create_physician(db, data)


@router.get(
    "/",
    response_model=list[schemas.PhysicianResponse],
    dependencies=[Depends(require_order_entry)]
)
def list_physicians(db: Session = Depends(get_db)):
    return physician_service.list_physicians(db)