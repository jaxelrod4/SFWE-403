# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the authentication and patient-account tests.

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import inspect, text, create_engine

from app.db import models
from app.db.enums import UserRole
from app.security import token_digest, verify_password
from conftest import PASSWORD

PATIENT = {
    "name": "Test Patient", "date_of_birth": "1990-01-02",
    "address": "123 Test Street", "phone_number": "520-555-0100",
    "email": "test.patient@example.com", "insurance_provider": "Test Insurance",
    "insurance_policy": "POL-123",
}


def test_login_returns_private_expiring_token(client, db):
    response = client.post("/api/auth/login", json={"email": " MANAGER@EXAMPLE.COM ", "password": PASSWORD})
    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer" and payload["expires_in"] == 1800
    assert response.headers["cache-control"] == "no-store"
    session = db.query(models.LoginSession).one()
    assert session.token_hash == token_digest(payload["access_token"])
    assert session.token_hash != payload["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {payload['access_token']}"})
    assert me.json()["role"] == "manager"
    assert "password_hash" not in me.text


@pytest.mark.parametrize("email,password", [
    ("missing@example.com", PASSWORD), ("manager@example.com", "incorrect"),
    ("manager@example.com", "a" * 73),
])
def test_invalid_credentials(client, email, password):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials or account locked"


@pytest.mark.parametrize("path", ["/api/patients/", "/api/accounts/", "/api/staff/", "/api/auth/me"])
def test_anonymous_and_forged_tokens_denied(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer forged"}).status_code == 401


@pytest.mark.parametrize("role", [role.value for role in UserRole])
def test_role_access_and_patient_creation(client, db, sign_in, role):
    headers = sign_in(role)
    response = client.post("/api/patients/", json=PATIENT, headers=headers)
    allowed = role in {"manager", "collector", "technician", "cashier"}
    assert response.status_code == (201 if allowed else 403)
    if allowed:
        patient_id = response.json()["id"]
        assert response.json()["address"] == PATIENT["address"]
        assert response.json()["insurance_policy"] == "POL-123"
        assert response.json()["user_account"] is None
        assert client.get(f"/api/patients/{patient_id}", headers=headers).json()["name"] == PATIENT["name"]
        assert db.get(models.Patient, patient_id).date_of_birth.isoformat() == "1990-01-02"
    for path in ["/api/accounts/", "/api/staff/"]:
        assert client.get(path, headers=headers).status_code == (200 if role == "manager" else 403)


def test_patient_login_created_atomically_and_cannot_escalate_role(client, db, sign_in):
    headers = sign_in("cashier")
    payload = {**PATIENT, "user_account": {"email": "new.patient@example.com", "password": PASSWORD, "role": "patient"}}
    response = client.post("/api/patients/", json=payload, headers=headers)
    assert response.status_code == 201
    assert response.json()["user_account"]["role"] == "patient"
    user = db.query(models.UserAccount).filter_by(email="new.patient@example.com").one()
    assert user.patient.id == response.json()["id"]
    assert user.password_hash != PASSWORD and verify_password(PASSWORD, user.password_hash)
    assert "password_hash" not in response.text
    assert client.post("/api/patients/", json=payload, headers=headers).status_code == 409
    assert db.query(models.Patient).count() == 1
    payload["user_account"]["role"] = "manager"
    assert client.post("/api/patients/", json=payload, headers=headers).status_code == 422
    assert db.query(models.Patient).count() == 1


@pytest.mark.parametrize("changes", [{"address": " "}, {"name": ""}, {"phone_number": " "}, {"date_of_birth": "2999-01-01"}])
def test_patient_validation(client, db, sign_in, changes):
    assert client.post("/api/patients/", json={**PATIENT, **changes}, headers=sign_in()).status_code == 422
    assert db.query(models.Patient).count() == 0


def test_first_login_requires_new_password_and_revokes_sessions(client, db, sign_in):
    user = db.query(models.UserAccount).filter_by(role=UserRole.collector).one()
    user.password_change_required = True
    db.commit()
    headers = sign_in("collector")
    assert client.get("/api/patients/", headers=headers).status_code == 403
    change = {"current_password": "wrong", "password": "Changed123!"}
    assert client.post("/api/auth/change-password", json=change, headers=headers).status_code == 401
    change["current_password"] = PASSWORD
    change["password"] = PASSWORD
    assert client.post("/api/auth/change-password", json=change, headers=headers).status_code == 422
    change["password"] = "Changed123!"
    assert client.post("/api/auth/change-password", json=change, headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert not user.password_change_required
    assert client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 401
    response = client.post("/api/auth/login", json={"email": user.email, "password": change["password"]})
    assert response.status_code == 200 and not response.json()["password_change_required"]
    assert client.get("/api/patients/", headers={"Authorization": f"Bearer {response.json()['access_token']}"}).status_code == 200


def test_logout_and_expired_sessions(client, db, sign_in):
    headers = sign_in()
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    headers = sign_in()
    session = db.query(models.LoginSession).one()
    session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_lockout_revokes_tokens_notifies_once_and_requires_manager(client, db, sign_in):
    collector_headers = sign_in("collector")
    manager_headers = sign_in()
    user = db.query(models.UserAccount).filter_by(role=UserRole.collector).one()
    with patch("app.services.auth_service.notify_manager_lockout") as notify:
        for attempt in range(5):
            response = client.post("/api/auth/login", json={"email": user.email, "password": "incorrect"})
            assert response.status_code == 401
            assert user.failed_login_attempts == attempt + 1
        notify.assert_called_once_with(db, user)
        assert client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 401
        assert notify.call_count == 1
    assert client.get("/api/auth/me", headers=collector_headers).status_code == 401
    assert client.post(f"/api/accounts/{user.id}/unlock", headers=sign_in("cashier")).status_code == 403
    assert client.post(f"/api/accounts/{user.id}/unlock").status_code == 401
    assert client.post(f"/api/accounts/{user.id}/unlock", headers=manager_headers).status_code == 200
    assert user.failed_login_attempts == 0
    assert client.get("/api/auth/me", headers=collector_headers).status_code == 401
    sign_in("collector")


def test_success_resets_sequential_failures(client, db, sign_in):
    for _ in range(4):
        client.post("/api/auth/login", json={"email": "collector@example.com", "password": "wrong"})
    sign_in("collector")
    user = db.query(models.UserAccount).filter_by(role=UserRole.collector).one()
    assert user.failed_login_attempts == 0
    client.post("/api/auth/login", json={"email": user.email, "password": "wrong"})
    assert user.failed_login_attempts == 1


def test_only_manager_can_create_accounts_and_staff(client, db, sign_in):
    payload = {"email": " NEW.STAFF@example.com ", "password": PASSWORD, "role": "technician"}
    staff = {"name": "Test Staff", "date_of_birth": "1990-01-01", "phone_number": "520-555-0100", "user_account": payload}
    for path, data in [("/api/accounts/", payload), ("/api/staff/", staff)]:
        assert client.post(path, json=data).status_code == 401
        assert client.post(path, json=data, headers=sign_in("technician")).status_code == 403
    headers = sign_in()
    response = client.post("/api/staff/", json=staff, headers=headers)
    assert response.status_code == 201
    assert response.json()["user_account"]["email"] == "new.staff@example.com"
    assert client.post("/api/staff/", json=staff, headers=headers).status_code == 409
    assert db.query(models.Staff).count() == 1
    payload["email"] = "external@example.com"
    payload["role"] = "patient"
    assert client.post("/api/staff/", json=staff, headers=headers).status_code == 422
    payload["role"] = "provider"
    assert client.post("/api/accounts/", json=payload, headers=headers).status_code == 201


@pytest.mark.parametrize("password", ["short", " " * 10, "x" * 73, "é" * 37])
def test_reject_invalid_passwords(client, sign_in, password):
    response = client.post("/api/accounts/", json={"email": "new@example.com", "password": password, "role": "patient"}, headers=sign_in())
    assert response.status_code == 422


def test_lockout_email_uses_configured_smtp(db, monkeypatch):
    from app.services.notification_service import notify_manager_lockout
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_FROM", "clms@example.com")
    monkeypatch.setenv("SMTP_USER", "clms")
    monkeypatch.setenv("SMTP_PASSWORD", "test-secret")
    user = db.query(models.UserAccount).filter_by(role=UserRole.collector).one()
    with patch("app.services.notification_service.smtplib.SMTP") as smtp:
        notify_manager_lockout(db, user)
        connection = smtp.return_value.__enter__.return_value
        connection.starttls.assert_called_once()
        connection.login.assert_called_once_with("clms", "test-secret")
        message = connection.send_message.call_args.args[0]
        assert message["To"] == "manager@example.com"
        assert str(user.id) in message.get_content()
        assert PASSWORD not in message.get_content()


def test_migration_is_repeatable_and_preserves_legacy_records(monkeypatch):
    from app import migrate
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE user_accounts (id INTEGER PRIMARY KEY, email VARCHAR, role VARCHAR, password_hash VARCHAR, failed_login_attempts INTEGER)"))
        connection.execute(text("CREATE TABLE patients (id INTEGER PRIMARY KEY, name VARCHAR)"))
        connection.execute(text("INSERT INTO patients VALUES (1, 'Existing Patient')"))
        connection.execute(text("INSERT INTO user_accounts VALUES (1, 'existing@example.com', 'manager', 'hash', 0)"))
    monkeypatch.setattr(migrate, "engine", engine)
    migrate.migrate()
    migrate.migrate()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT name, address FROM patients")).one() == ("Existing Patient", None)
        assert connection.execute(text("SELECT password_change_required FROM user_accounts")).scalar() == 1
        assert inspect(connection).has_table("login_sessions")
    engine.dispose()


def test_legacy_mixed_case_email_cannot_be_duplicated(client, db, sign_in):
    headers = sign_in()
    user = db.query(models.UserAccount).filter_by(role=UserRole.collector).one()
    user.email = "Collector@Example.com"
    db.commit()
    account = {"email": "collector@example.com", "password": PASSWORD, "role": "patient"}
    staff = {"name": "Staff", "date_of_birth": "1990-01-01", "phone_number": "520-555-0100",
             "user_account": {**account, "role": "collector"}}
    for path, payload in [("/api/accounts/", account), ("/api/staff/", staff),
                          ("/api/patients/", {**PATIENT, "user_account": account})]:
        assert client.post(path, json=payload, headers=headers).status_code == 409
    assert db.query(models.Patient).count() == 0
    assert db.query(models.Staff).count() == 0
    sign_in("collector")


def test_update_patient_information(client, db, sign_in):
    headers = sign_in("manager")

    response = client.post(
        "/api/patients/",
        json=PATIENT,
        headers=headers
    )
    assert response.status_code == 201

    patient_id = response.json()["id"]

    response = client.patch(
        f"/api/patients/{patient_id}",
        json={"phone_number": "520-555-9999"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["phone_number"] == "520-555-9999"
    assert response.json()["name"] == PATIENT["name"]
    assert response.json()["address"] == PATIENT["address"]

    patient = db.get(models.Patient, patient_id)
    assert patient.phone_number == "520-555-9999"
    

@pytest.mark.parametrize("changes", [
    {"name": ""},
    {"name": None},
    {"address": " "},
    {"phone_number": None},
    {"date_of_birth": "2999-01-01"},
    {"date_of_birth": None}
])
def test_update_patient_validation(client, db, sign_in, changes):
    headers = sign_in("manager")

    response = client.post(
        "/api/patients/",
        json=PATIENT,
        headers=headers
    )
    assert response.status_code == 201

    patient_id = response.json()["id"]

    response = client.patch(
        f"/api/patients/{patient_id}",
        json=changes,
        headers=headers
    )

    assert response.status_code == 422

    patient = db.get(models.Patient, patient_id)
    assert patient.name == PATIENT["name"]
    assert patient.address == PATIENT["address"]
    assert patient.phone_number == PATIENT["phone_number"]
    assert patient.date_of_birth.isoformat() == PATIENT["date_of_birth"]


