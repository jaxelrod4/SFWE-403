from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas
from app.db.database import get_db
from app.security import require_manager
from app.services import lab_test_service


router = APIRouter(
    prefix="/api/lab-tests",
    tags=["Lab Tests"],
    dependencies=[Depends(require_manager)]
)


@router.post(
    "/definitions",
    response_model=schemas.LabTestDefinitionResponse,
    status_code=201
)
def create_definition(
    data: schemas.LabTestDefinitionCreate,
    db: Session = Depends(get_db)
):
    return lab_test_service.create_definition(db, data)

@router.get(
    "/definitions",
    response_model=list[schemas.LabTestDefinitionResponse]
)
def list_definitions(db: Session = Depends(get_db)):
    return lab_test_service.list_definitions(db)

@router.post(
    "/runs",
    response_model=schemas.LabTestRunResponse,
    status_code=201
)
def create_run(
    data: schemas.LabTestRunCreate,
    db: Session = Depends(get_db)
):
    return lab_test_service.create_run(db, data)


@router.post(
    "/runs/{run_id}/start",
    response_model=schemas.LabTestRunResponse
)
def start_run(
    run_id: int,
    db: Session = Depends(get_db),
    manager=Depends(require_manager)
):
    return lab_test_service.start_run(db, run_id, manager.id)

@router.get(
    "/runs",
    response_model=list[schemas.LabTestRunResponse]
)
def list_runs(db: Session = Depends(get_db)):
    return lab_test_service.list_runs(db)

@router.get(
    "/runs/{run_id}",
    response_model=schemas.LabTestRunResponse
)
def get_run(
    run_id: int,
    db: Session = Depends(get_db)
):
    return lab_test_service.get_run(db, run_id)


@router.get(
    "/runs/{run_id}/consumption",
    response_model=list[schemas.LabTestConsumptionResponse]
)
def list_consumption(
    run_id: int,
    db: Session = Depends(get_db)
):
    return lab_test_service.list_consumption(db, run_id)