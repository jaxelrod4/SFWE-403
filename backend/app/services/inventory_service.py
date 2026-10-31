from datetime import date
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app import schemas
from app.db.models import InventoryItem, InventoryTransaction, SupplyOrder

MAX_QUANTITY = Decimal("999999999.999")

def create_item(db: Session,data: schemas.InventoryItemCreate):
    item = InventoryItem(
        name=data.name,
        unit=data.unit,
        quantity=Decimal("0"),
        expiration_date=data.expiration_date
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
        values_to_update = {"quantity": InventoryItem.quantity + data.quantity}
        if data.expiration_date is not None:
            values_to_update["expiration_date"] = data.expiration_date

        statement = (
            update(InventoryItem)
            .where(
                InventoryItem.id == item_id,
                InventoryItem.quantity <= MAX_QUANTITY - data.quantity
            )
            .values(**values_to_update)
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

def remove_inventory(
    db: Session,
    item_id: int,
    data: schemas.InventoryRemove,
    user_id: int
):
    try:
        # Check stock and subtract in one database operation.
        statement = (
            update(InventoryItem)
            .where(
                InventoryItem.id == item_id,
                InventoryItem.quantity >= data.quantity
            )
            .values(
                quantity=InventoryItem.quantity - data.quantity
            )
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
                detail="Not enough stock for this removal"
            )

        transaction = InventoryTransaction(
            inventory_item_id=item_id,
            transaction_type="removed",
            quantity=data.quantity,
            reason=data.reason,
            user_id=user_id
        )

        db.add(transaction)

        # Save the stock change and removal record together.
        db.commit()

    except Exception:
        db.rollback()
        raise

    item = db.get(InventoryItem, item_id)
    db.refresh(item)
    return item


def list_transactions(db: Session, item_id: int):
    item = db.get(InventoryItem, item_id)

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Inventory item not found"
        )

    statement = (
        select(InventoryTransaction)
        .where(InventoryTransaction.inventory_item_id == item_id)
        .order_by(
            InventoryTransaction.created_at.desc(),
            InventoryTransaction.id.desc()
        )
    )

    return db.execute(statement).scalars().all()       


def check_availability(
    db: Session,
    item_id: int | None = None
) -> list[schemas.ReagentAvailabilityResponse]:
    statement = select(InventoryItem).order_by(InventoryItem.name)
    if item_id is not None:
        statement = statement.where(InventoryItem.id == item_id)

    items = db.execute(statement).scalars().all()
    if item_id is not None and not items:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    today = date.today()
    results = []
    for item in items:
        is_expired = (
            item.expiration_date is not None and item.expiration_date < today
        )
        is_available = item.quantity > Decimal("0") and not is_expired
        results.append(
            schemas.ReagentAvailabilityResponse(
                id=item.id,
                name=item.name,
                unit=item.unit,
                quantity=item.quantity,
                expiration_date=item.expiration_date,
                is_expired=is_expired,
                is_available=is_available,
            )
        )
    return results


def create_supply_order(
    db: Session,
    data: schemas.SupplyOrderCreate,
    user_id: int
) -> SupplyOrder:
    try:
        item = db.get(InventoryItem, data.inventory_item_id)
        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Inventory item not found"
            )

        order = SupplyOrder(
            inventory_item_id=data.inventory_item_id,
            quantity=data.quantity,
            status="ordered",
            ordered_by_user_id=user_id
        )
        db.add(order)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return order