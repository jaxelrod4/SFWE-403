# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the Sprint 5 reporting and audit tests.

from datetime import date, datetime, timedelta, timezone

from app.db.models import LabTestConsumption, LabTestDefinition, LabTestRun, Patient


def utc_today_path(report):
    today = datetime.now(timezone.utc).date()
    return f"/api/reports/{report}?start={today}&end={today}"


def make_run(db):
    definition = LabTestDefinition(name="Demo assay")
    db.add(definition)
    db.flush()
    run = LabTestRun(test_definition_id=definition.id)
    db.add(run)
    db.commit()
    return run


def test_payment_and_audit_reports(client, db, sign_in):
    run = make_run(db)
    cashier = sign_in("cashier")
    manager = sign_in()
    url = f"/api/reports/payments/{run.id}"
    when = datetime.now(timezone.utc) - timedelta(days=3)
    payload = {"amount": "42.35", "method": "debit", "paid_at": when.isoformat()}

    assert client.put(url, json=payload, headers=sign_in("technician")).status_code == 403
    assert client.put(url, json=payload, headers=cashier).status_code == 204
    assert client.put(url, json=payload, headers=cashier).status_code == 204
    assert client.put(url, json={**payload, "amount": "43.10"}, headers=cashier).status_code == 409
    report = f"/api/reports/financial?start={when.date()}&end={when.date()}"
    assert client.get(report, headers=cashier).status_code == 403
    assert client.get(report, headers=manager).json() == {
        "currency": "USD", "payment_count": 1, "gross_receipts": "42.35", "average_payment": "42.35",
        "by_method": [{"method": "debit", "count": 1, "total": "42.35"}],
    }
    assert client.get(utc_today_path("financial"), headers=manager).json()["payment_count"] == 0

    assert client.post("/api/auth/logout", headers=cashier).status_code == 204
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "bad"}).status_code == 401
    audit_url = utc_today_path("audit")
    events = client.get(audit_url, headers=manager).json()["events"]
    assert [e["action"] for e in events].count("record_payment") == 1
    assert any(e["action"] == "login_rejected" and e["actor_id"] is None for e in events)
    logout = next(e for e in events if e["action"] == "logout")
    payment = next(e for e in events if e["action"] == "record_payment")
    assert logout["actor_id"] == payment["actor_id"]
    assert payment["resource_id"] == run.id
    assert payment["route"] == "/api/reports/payments/{run_id}"
    assert "42.35" not in str(events) and "bad" not in str(events)
    first_page = client.get(audit_url + "&limit=1", headers=manager).json()
    second_page = client.get(audit_url + "&limit=1&offset=1", headers=manager).json()
    assert first_page["next_offset"] == 1
    assert first_page["events"][0]["id"] > second_page["events"][0]["id"]


def test_inventory_uses_persisted_receipt_removal_and_usage(client, db, sign_in):
    manager = sign_in()
    item = client.post("/api/inventory/", headers=manager, json={
        "name": "Buffer", "unit": "mL", "max_quantity": 100,
    }).json()
    url = f"/api/inventory/{item['id']}"
    assert client.post(url + "/receive", headers=manager, json={"quantity": 20}).status_code == 200
    assert client.post(url + "/remove", headers=manager, json={"quantity": 3, "reason": "Damaged"}).status_code == 200
    run = make_run(db)
    db.add(LabTestConsumption(test_run_id=run.id, inventory_item_id=item["id"], quantity=2))
    db.commit()
    history = client.get(url + "/transactions", headers=manager).json()
    assert [row["transaction_type"] for row in history] == ["removed"]
    result = client.get(utc_today_path("inventory"), headers=manager)
    assert result.status_code == 200
    assert result.json()["items"][0] == {
        "item_id": item["id"], "name": "Buffer", "unit": "mL", "received": 20, "removed": 3,
        "consumed": 2, "net_recorded": 15, "current_quantity": 17, "expiration_date": None,
    }
    events = client.get(utc_today_path("audit"), headers=manager).json()["events"]
    assert {e["action"] for e in events} >= {"create_inventory", "receive_supplies", "remove_inventory"}


def test_activity_links_specimen_to_machine_and_records_manual_edits(client, db, sign_in):
    run = make_run(db)
    patient = Patient(name="Example Patient", date_of_birth=date(1990, 1, 1))
    db.add(patient)
    db.commit()
    manager, collector, technician = sign_in(), sign_in("collector"), sign_in("technician")
    response = client.post("/api/samples/", headers=collector, json={
        "patient_id": patient.id, "test_run_id": run.id, "sample_type": "blood", "amount": 1, "units": "mL",
    })
    assert response.status_code == 201, response.text
    run.status = "started"
    run.started_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    assert client.put(f"/api/operations/runs/{run.id}/result", headers=technician, json={
        "machine_id": "m-01", "received_at": datetime.now(timezone.utc).isoformat(),
    }).status_code == 204
    created = client.post("/api/patient-records/", headers=technician, json={
        "patient_id": patient.id, "test_type": "Manual assay", "test_date": date.today().isoformat(),
    })
    assert created.status_code == 201, created.text
    record_id = created.json()["id"]
    assert client.patch(f"/api/patient-records/{record_id}", headers=technician, json={"status": "Completed"}).status_code == 200
    assert client.delete(f"/api/patient-records/{record_id}", headers=manager).status_code == 204

    url = utc_today_path("test-activity")
    assert client.get(url, headers=sign_in("patient")).status_code == 403
    report = client.get(url, headers=collector).json()
    assert len(report["runs"]) == 1
    row = report["runs"][0]
    assert row["patient_name"] == "Example Patient"
    assert row["sample_number"] == response.json()["barcode"]
    assert row["collector"] == "collector@example.com"
    assert row["machine_id"] == "M-01"
    assert row["started_at"] and row["collected_at"] and row["received_at"]
    assert [r["action"] for r in report["record_events"]] == [
        "delete_patient_record", "update_patient_record", "create_patient_record",
    ]
