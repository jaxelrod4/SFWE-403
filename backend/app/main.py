from fastapi import FastAPI
from sqlalchemy import text
from app.db.database import engine, Base
from app.db import models
from app.routers import patients, accounts, staff, auth, inventory, patient_records, lab_tests

Base.metadata.create_all(bind=engine)


app = FastAPI()
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(accounts.router)
app.include_router(staff.router)
app.include_router(inventory.router)
app.include_router(patient_records.router)
app.include_router(lab_tests.router)


@app.get("/")
def hello():
    return {"message": "CLMS backend is running"}


@app.get("/db-check")
def db_check():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"database": "connected"}