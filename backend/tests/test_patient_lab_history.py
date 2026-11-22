from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.db import models
from app.db.enums import SampleType


def create_patient(db, name="Test Patient"):
    patient = models.Patient(
        name=name,
        address="123 Test Street",
        date_of_birth=date(1995, 6, 15),
        phone_number="520-555-0100"
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


def create_sample(db, patient_id, test_run_id=None):
    collector = db.query(models.UserAccount).filter_by(
        email="collector@example.com"
    ).one()

    sample = models.Sample(
        patient_id=patient_id,
        test_run_id=test_run_id,
        sample_type=SampleType.blood,
        amount=Decimal("5.000"),
        units="mL",
        collected_by_user_id=collector.id
    )
    db.add(sample)
    db.commit()
    db.refresh(sample)
    return sample


def test_get_empty_patient_lab_history(client, db, sign_in):
    patient = create_patient(db)

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200
    assert response.json() == {
        "patient_id": patient.id,
        "samples": [],
        "test_records": []
    }


def test_get_patient_lab_history_not_found(client, sign_in):
    response = client.get(
        "/api/patients/999999/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Patient not found"


def test_get_unlinked_sample_history(client, db, sign_in):
    patient = create_patient(db)
    sample = create_sample(db, patient.id)

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200

    samples = response.json()["samples"]
    assert len(samples) == 1
    assert samples[0]["id"] == sample.id
    assert samples[0]["barcode"] is None
    assert samples[0]["test_run_id"] is None
    assert samples[0]["test_name"] is None
    assert samples[0]["test_status"] is None
    assert samples[0]["started_at"] is None


def test_get_linked_sample_history(client, db, sign_in):
    patient = create_patient(db)

    definition = models.LabTestDefinition(
        name="Complete Blood Count"
    )
    db.add(definition)
    db.flush()

    started_at = datetime.now(timezone.utc)

    run = models.LabTestRun(
        test_definition_id=definition.id,
        status="started",
        started_at=started_at
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    sample = create_sample(db, patient.id, run.id)

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200

    samples = response.json()["samples"]
    assert len(samples) == 1
    assert samples[0]["id"] == sample.id
    assert samples[0]["test_run_id"] == run.id
    assert samples[0]["test_name"] == "Complete Blood Count"
    assert samples[0]["test_status"] == "started"
    assert samples[0]["started_at"] is not None


def test_get_patient_test_records(client, db, sign_in):
    patient = create_patient(db)

    record = models.PatientRecord(
        patient_id=patient.id,
        test_type="Complete Blood Count",
        test_date=date(2026, 11, 21),
        result="Normal",
        status="Completed"
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200

    records = response.json()["test_records"]
    assert len(records) == 1
    assert records[0]["id"] == record.id
    assert records[0]["test_type"] == "Complete Blood Count"
    assert records[0]["result"] == "Normal"


def test_deleted_records_excluded(client, db, sign_in):
    patient = create_patient(db)

    record = models.PatientRecord(
        patient_id=patient.id,
        test_type="Deleted Test",
        test_date=date(2026, 11, 21),
        status="Completed",
        is_deleted=True
    )
    db.add(record)
    db.commit()

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200
    assert response.json()["test_records"] == []


def test_patient_history_isolation(client, db, sign_in):
    patient_one = create_patient(db, "Patient One")
    patient_two = create_patient(db, "Patient Two")

    create_sample(db, patient_one.id)

    response = client.get(
        f"/api/patients/{patient_two.id}/lab-history",
        headers=sign_in("manager")
    )

    assert response.status_code == 200
    assert response.json() == {
        "patient_id": patient_two.id,
        "samples": [],
        "test_records": []
    }


def test_history_requires_authentication(client):
    response = client.get("/api/patients/1/lab-history")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


@pytest.mark.parametrize("role", ["patient", "provider"])
def test_history_forbidden_roles(client, sign_in, role):
    response = client.get(
        "/api/patients/1/lab-history",
        headers=sign_in(role)
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )


@pytest.mark.parametrize(
    "role",
    ["manager", "collector", "technician", "cashier"]
)
def test_history_allowed_staff_roles(client, db, sign_in, role):
    patient = create_patient(db)

    response = client.get(
        f"/api/patients/{patient.id}/lab-history",
        headers=sign_in(role)
    )

    assert response.status_code == 200
    assert response.json()["patient_id"] == patient.id