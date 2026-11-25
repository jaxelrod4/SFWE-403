from fastapi import APIRouter, Depends, Query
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
    db: Session = Depends(get_db),
    manager=Depends(require_manager),
):
    return inventory_service.receive_supplies(db, item_id, data, manager.id)

@router.post(
    "/{item_id}/remove",
    response_model=schemas.InventoryItemResponse
)
def remove_inventory(
    item_id: int,
    data: schemas.InventoryRemove,
    db: Session = Depends(get_db),
    manager=Depends(require_manager)
):
    return inventory_service.remove_inventory(
        db,
        item_id,
        data,
        user_id=manager.id
    )

@router.get(
    "/{item_id}/transactions",
    response_model=list[schemas.InventoryTransactionResponse]
)
def list_transactions(
    item_id: int,
    db: Session = Depends(get_db)
):
    return inventory_service.list_transactions(db, item_id)

@router.get(
    "/availability",
    response_model=list[schemas.ReagentAvailabilityResponse]
)
def check_reagent_availability(
    item_id: int | None = Query(default=None),
    db: Session = Depends(get_db)
):
    return inventory_service.check_availability(db, item_id=item_id)

@router.post(
    "/orders",
    response_model=schemas.SupplyOrderResponse,
    status_code=201
)
def order_new_supplies(
    data: schemas.SupplyOrderCreate,
    db: Session = Depends(get_db),
    manager=Depends(require_manager)
):
    return inventory_service.create_supply_order(
        db,
        data,
        user_id=manager.id
    )
