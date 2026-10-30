from datetime import date
from app.db import models


def test_create_patient_record(client, db, sign_in):
    # Create a patient in the test database
    patient = models.Patient(
        name="Test Patient",
        address="123 Test Street",
        date_of_birth=date(1995, 6, 15),
        phone_number="520-555-0100",
        email="test.patient@example.com"
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    # Create a laboratory record using the API
    response = client.post(
        "/api/patient-records/",
        headers=sign_in("manager"),
        json={
            "patient_id": patient.id,
            "test_type": "Complete Blood Count (CBC)",
            "test_date": "2026-10-30",
            "result": "Normal",
            "status": "Completed"
        }
    )

    # Verify successful creation
    assert response.status_code == 201

    data = response.json()

    assert data["patient_id"] == patient.id
    assert data["test_type"] == "Complete Blood Count (CBC)"
    assert data["test_date"] == "2026-10-30"
    assert data["result"] == "Normal"
    assert data["status"] == "Completed"
    assert "id" in data

def test_get_patient_record(client, db, sign_in):
    # Create a patient in the test database
    patient = models.Patient(
        name="Test Patient",
        address="123 Test Street",
        date_of_birth=date(1995, 6, 15),
        phone_number="520-555-0100",
        email="test.patient@example.com"
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    # Create a laboratory record directly in the database
    record = models.PatientRecord(
        patient_id=patient.id,
        test_type="Complete Blood Count (CBC)",
        test_date=date(2026, 10, 30),
        result="Normal",
        status="Completed"
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    # Retrieve the laboratory record through the API
    response = client.get(
        f"/api/patient-records/{record.id}",
        headers=sign_in("manager")
    )

    # Verify successful retrieval
    assert response.status_code == 200

    data = response.json()

    assert data["id"] == record.id
    assert data["patient_id"] == patient.id
    assert data["test_type"] == "Complete Blood Count (CBC)"
    assert data["test_date"] == "2026-10-30"
    assert data["result"] == "Normal"
    assert data["status"] == "Completed"

def test_update_patient_record(client, db, sign_in):
    # Create a patient in the test database
    patient = models.Patient(
        name="Test Patient",
        address="123 Test Street",
        date_of_birth=date(1995, 6, 15),
        phone_number="520-555-0100",
        email="test.patient@example.com"
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    # Create a laboratory record
    record = models.PatientRecord(
        patient_id=patient.id,
        test_type="Complete Blood Count (CBC)",
        test_date=date(2026, 10, 30),
        result="Normal",
        status="Completed"
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    # Update the laboratory record through the API
    response = client.patch(
        f"/api/patient-records/{record.id}",
        headers=sign_in("manager"),
        json={
            "result": "Elevated white blood cell count",
            "status": "Reviewed"
        }
    )

    # Verify successful update
    assert response.status_code == 200

    data = response.json()

    assert data["id"] == record.id
    assert data["patient_id"] == patient.id
    assert data["test_type"] == "Complete Blood Count (CBC)"
    assert data["test_date"] == "2026-10-30"
    assert data["result"] == "Elevated white blood cell count"
    assert data["status"] == "Reviewed"

    # Verify the changes were saved in the database
    db.refresh(record)

    assert record.result == "Elevated white blood cell count"
    assert record.status == "Reviewed"

def test_create_record_patient_not_found(client, sign_in):
    # Attempt to create a record for a nonexistent patient
    response = client.post(
        "/api/patient-records/",
        headers=sign_in("manager"),
        json={
            "patient_id": 99999,
            "test_type": "Complete Blood Count (CBC)",
            "test_date": "2026-10-30",
            "result": "Normal",
            "status": "Completed"
        }
    )

    # Verify the API rejects the request
    assert response.status_code == 404
    assert response.json()["detail"] == "Patient not found"


def test_update_record_not_found(client, sign_in):
    # Attempt to update a nonexistent laboratory record
    response = client.patch(
        "/api/patient-records/9999999",
        headers=sign_in("manager"),
        json={
            "result": "Updated Result",
            "status": "Reviewed"
        }
    )

    # Verify the API rejects the request
    assert response.status_code == 404
    assert response.json()["detail"] == "Patient record not found"

def test_create_record_invalid_test_type(client, sign_in):
    # Attempt to create a record with an empty test type
    response = client.post(
        "/api/patient-records/",
        headers=sign_in("manager"),
        json={
            "patient_id": 1,
            "test_type": "",
            "test_date": "2026-10-30",
            "result": "Normal",
            "status": "Completed"
        }
    )

    # Verify the API rejects invalid input
    assert response.status_code == 422


def test_get_record_without_authentication(client):
    # Attempt to retrieve a record without logging in
    response = client.get("/api/patient-records/1")

    # Verify authentication is required
    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


def test_get_record_with_patient_role(client, sign_in):
    # Attempt to retrieve a record using a patient account
    response = client.get(
        "/api/patient-records/1",
        headers=sign_in("patient")
    )

    # Verify patients cannot access the lab staff endpoint
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )