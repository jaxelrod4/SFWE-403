from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app import schemas
from app.services import inventory_service
from app.security import require_manager

router = APIRouter(prefix="/api/inventory", tags=["Inventory"], dependencies=[Depends(require_manager)])

@router.post("/", response_model=schemas.InventoryItemResponse, status_code=201)
def create_inventory(data: schemas.InventoryItemCreate, db: Session = Depends(get_db)):
    return inventory_service.create_item(db, data)

@router.get("/", response_model=list[schemas.InventoryItemResponse])
def list_items(db: Session = Depends(get_db)):
    return inventory_service.list_items(db)

@router.post(
    "/{item_id}/receive",
    response_model=schemas.InventoryItemResponse
)
def receive_supplies(
    item_id: int,
    data: schemas.InventoryReceive,
    db: Session = Depends(get_db)
):
    return inventory_service.receive_supplies(db, item_id, data)