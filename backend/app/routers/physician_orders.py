from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app import schemas
from app.db.database import get_db
from app.security import require_order_entry
from app.services import physician_order_service


router = APIRouter(
    prefix="/api/physician-orders",
    tags=["Physician Test Orders"],
    dependencies=[Depends(require_order_entry)]
)


@router.post(
    "/",
    response_model=schemas.PhysicianTestOrderResponse,
    status_code=201
)
def create_order(
    data: schemas.PhysicianTestOrderCreate,
    db: Session = Depends(get_db),
    user=Depends(require_order_entry)
):
    return physician_order_service.create_order(db, data, user.id)


@router.get(
    "/",
    response_model=list[schemas.PhysicianTestOrderResponse]
)
def list_orders(
    patient_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db)
):
    return physician_order_service.list_orders(db, patient_id)


@router.get(
    "/{order_id}",
    response_model=schemas.PhysicianTestOrderResponse
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    return physician_order_service.get_order(db, order_id)