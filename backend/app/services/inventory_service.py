from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from datetime import date, timedelta
from app import schemas
from app.db.models import InventoryItem, InventoryTransaction
from app.services import notification_service
from app.db.enums import NotificationType, UserRole

MAX_QUANTITY = Decimal("999999999.999")
EXPIRY_WARNING_DAYS = 30

def check_expiring_items(db: Session):
    cutoff = date.today() + timedelta(days=EXPIRY_WARNING_DAYS)
    items = db.execute(
        select(InventoryItem).where(
            InventoryItem.expiration_date.is_not(None),
            InventoryItem.expiration_date <= cutoff,
            InventoryItem.expiry_notified == False,
        )
    ).scalars().all()

    for item in items:
        if item.expiration_date < date.today():
            msg = f"{item.name} expired on {item.expiration_date}"
        else:
            msg = f"{item.name} expires on {item.expiration_date}"
        notification_service.notify_role(
            db,
            role=UserRole.manager,
            msg=msg,
            notification_type=NotificationType.stock_expiring,
        )
        item.expiry_notified = True

    db.commit()

def create_item(db: Session,data: schemas.InventoryItemCreate):
    item = InventoryItem(
        name=data.name,
        unit=data.unit,
        quantity=Decimal("0"),
        max_quantity=data.max_quantity,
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
            .returning(
                InventoryItem.name, InventoryItem.quantity, InventoryItem.max_quantity
            )
            .execution_options(synchronize_session=False)
        )

        row = db.execute(statement).first()

        if row is None:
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
        threshold = row.max_quantity * Decimal("0.2")
        old_quantity = row.quantity + data.quantity

        # only notify when this removal crosses the threshold
        if old_quantity >= threshold and row.quantity < threshold:
            notification_service.notify_role(db, f"{row.name} is low on stock", NotificationType.low_inventory, UserRole.manager)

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