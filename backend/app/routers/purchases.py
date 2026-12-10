# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the simulated checkout and receipt routes.

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.security import require_lab_staff
from app.services import purchase_service

router = APIRouter(
    prefix="/api/purchases", tags=["Simulated Point of Sale"], dependencies=[Depends(require_lab_staff)]
)
Database = Annotated[Session, Depends(get_db)]
PositiveId = Annotated[int, Path(gt=0)]
PaymentMethod = Literal["cash", "debit", "credit"]


class PurchaseItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class PurchaseInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_id: UUID
    method: PaymentMethod
    signature_name: str = Field(min_length=1, max_length=120)
    signature_confirmed: Literal[True]
    items: list[PurchaseItemInput] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_runs(self):
        if len({item.run_id for item in self.items}) != len(self.items):
            raise ValueError("Each test run can appear only once in a purchase")
        return self


class PurchaseRun(BaseModel):
    run_id: int
    test_name: str
    sample_number: str | None


class ReceiptItem(PurchaseRun):
    model_config = ConfigDict(from_attributes=True)
    amount: Decimal


class Receipt(BaseModel):
    id: int
    created_at: datetime
    method: PaymentMethod
    currency: Literal["USD"]
    total: Decimal
    items: list[ReceiptItem]


@router.get("/runs/{run_id}", response_model=PurchaseRun)
def get_purchase_run(run_id: PositiveId, db: Database, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return purchase_service.get_purchase_run(db, run_id)


@router.post("/", status_code=201, response_model=Receipt)
def create_purchase(data: PurchaseInput, db: Database, response: Response, user=Depends(require_lab_staff)):
    response.headers["Cache-Control"] = "no-store"
    return purchase_service.create_purchase(db, data, user.id)


@router.get("/{purchase_id}", response_model=Receipt)
def get_receipt(purchase_id: PositiveId, db: Database, response: Response, user=Depends(require_lab_staff)):
    response.headers["Cache-Control"] = "no-store"
    return purchase_service.get_receipt(db, purchase_id, user)
