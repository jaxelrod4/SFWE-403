# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the operational reporting routes.

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.enums import UserRole
from app.security import require_roles
from app.services import operations_service

router = APIRouter(
    prefix="/api/operations",
    tags=["Operational Reports"],
    dependencies=[Depends(require_roles(UserRole.technician, UserRole.manager))],
)


class MachineReference(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    machine_id: str = Field(min_length=1, max_length=80)

    @field_validator("machine_id")
    @classmethod
    def normalize_machine_id(cls, value: str) -> str:
        normalized = value.upper()
        if len(normalized) > 80:
            raise ValueError("Machine ID must be at most 80 characters")
        return normalized


class ResultReceipt(MachineReference):
    received_at: AwareDatetime


class MaintenanceEntry(MachineReference):
    kind: Literal["calibration", "preventive", "repair"]
    performed_at: AwareDatetime
    downtime_minutes: int = Field(ge=0, le=2_147_483_647)


class MaintenanceResponse(MaintenanceEntry):
    model_config = ConfigDict(from_attributes=True)
    id: int

    @field_validator("performed_at", mode="before")
    @classmethod
    def normalize_timestamp(cls, value):
        return operations_service.as_utc(value)


class MachineMetrics(BaseModel):
    machine_id: str
    completed_runs: int
    average_run_minutes: float | None
    maintenance_downtime_minutes: int


class OperationalReport(BaseModel):
    completed_runs: int
    measured_turnarounds: int
    average_turnaround_minutes: float | None
    machines: list[MachineMetrics]
    maintenance: list[MaintenanceResponse]


@router.put("/runs/{run_id}/result", status_code=204)
def record_result(run_id: int, data: ResultReceipt, db: Session = Depends(get_db)):
    operations_service.record_result(db, run_id, data.machine_id, data.received_at)


@router.post("/maintenance", response_model=MaintenanceResponse, status_code=201)
def record_maintenance(data: MaintenanceEntry, db: Session = Depends(get_db)):
    return operations_service.record_maintenance(
        db, data.machine_id, data.kind, data.performed_at, data.downtime_minutes
    )


@router.get("/report", response_model=OperationalReport)
def generate_report(start: date, end: date, db: Session = Depends(get_db)):
    return operations_service.generate_report(db, start, end)
