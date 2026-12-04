from fastapi import Depends, FastAPI
from sqlalchemy import text
from app.db.database import engine, Base, SessionLocal
from app.db import models
from app.routers import patients, accounts, staff, auth, inventory, patient_records, lab_tests, physician, physician_orders, samples, laboratory
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from app.routers import operations, purchases, reporting
from app.services.audit_service import prepare_audit
from app.services import inventory_service
import logging

Base.metadata.create_all(bind=engine)

   

def run_expiry_check():
    try:
        with SessionLocal() as db:
            inventory_service.check_expiring_items(db)
    except Exception:
        logging.exception("Expiry check failed")

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_expiry_check, "cron", hour=6, timezone="America/Phoenix")   # every day at 6 AM
    scheduler.start()
    run_expiry_check()          # also check once at startup
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan, dependencies=[Depends(prepare_audit)])
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(accounts.router)
app.include_router(staff.router)
app.include_router(inventory.router)
app.include_router(patient_records.router)
app.include_router(lab_tests.router)
app.include_router(physician.router)
app.include_router(physician_orders.router)
app.include_router(samples.router)
app.include_router(laboratory.router)
app.include_router(operations.router)
app.include_router(reporting.router)
app.include_router(purchases.router)

@app.get("/")
def hello():
    return {"message": "CLMS backend is running"}


@app.get("/db-check")
def db_check():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"database": "connected"}