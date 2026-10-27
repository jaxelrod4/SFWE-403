from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app import schemas
from app.db.models import InventoryItem

MAX_QUANTITY = Decimal("999999999.999")

def create_item(db: Session,data: schemas.InventoryItemCreate):
    item = InventoryItem(
        name=data.name,
        unit=data.unit,
        quantity=Decimal("0")
    )
    try:
        db.add(item)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(item)
    return item

def list_items(db: Session):
    statement = select(InventoryItem).order_by(InventoryItem.name)
    return db.execute(statement).scalars().all()


def receive_supplies(
    db: Session,
    item_id: int,
    data: schemas.InventoryReceive
):
    try:
        statement = (
            update(InventoryItem)
            .where(
                InventoryItem.id == item_id,
                InventoryItem.quantity <= MAX_QUANTITY - data.quantity
            )
            .values(quantity=InventoryItem.quantity + data.quantity)
            .execution_options(synchronize_session=False)
        )    
        result = db.execute(statement)

        if result.rowcount == 0:
            item = db.get(InventoryItem, item_id)

            if item is None:
                raise HTTPException(
                    status_code=404,
                    detail="Inventory item not found"
                )

            raise HTTPException(
                status_code=400,
                detail="Received quantity would exceed the inventory limit"
            )

        db.commit()
        
    except Exception:
        db.rollback()
        raise

    item = db.get(InventoryItem, item_id)
    db.refresh(item)
    return item          