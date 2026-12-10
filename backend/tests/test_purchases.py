# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the simulated checkout and receipt tests.

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.db.models import LabTestDefinition, LabTestRun, Patient
from app.db.models import TestPurchase as Purchase, TestPurchaseItem as PurchaseItem


def create_run(db, name):
    definition = LabTestDefinition(name=name)
    db.add(definition)
    db.flush()
    run = LabTestRun(test_definition_id=definition.id)
    db.add(run)
    db.commit()
    return run.id


def checkout_payload(*runs, method="cash"):
    return {
        "request_id": str(uuid4()), "method": method, "signature_name": "Demo Customer",
        "signature_confirmed": True,
        "items": [{"run_id": run_id, "amount": price} for run_id, price in runs],
    }


@pytest.mark.parametrize("method", ["cash", "debit", "credit"])
def test_signed_multi_item_purchase_print_data_and_audit(client, db, sign_in, method):
    first = create_run(db, "Demo assay A")
    second = create_run(db, "Demo assay B")
    cashier = sign_in("cashier")
    manager = sign_in()
    collector = sign_in("collector")
    patient = sign_in("patient")
    patient_record = Patient(name="Demo Patient", date_of_birth=date(2000, 1, 1))
    db.add(patient_record)
    db.commit()
    sample = client.post("/api/samples/", headers=collector, json={
        "patient_id": patient_record.id,
        "test_run_id": first, "sample_type": "blood", "amount": 1, "units": "mL",
    })
    assert sample.status_code == 201
    barcode = sample.json()["barcode"]
    run_url = f"/api/purchases/runs/{first}"
    assert client.get(run_url, headers=cashier).json()["test_name"] == "Demo assay A"
    assert client.get(run_url, headers=patient).status_code == 403

    payload = checkout_payload((first, "12.35"), (second, "18.25"), method=method)
    url = "/api/purchases/"
    assert client.post(url, json=payload, headers=patient).status_code == 403
    response = client.post(url, json=payload, headers=cashier)
    assert response.status_code == 201, response.text
    receipt = response.json()
    assert receipt["method"] == method
    assert receipt["total"] == "30.60"
    assert receipt["currency"] == "USD"
    assert [item["run_id"] for item in receipt["items"]] == [first, second]
    assert receipt["items"][0]["sample_number"] == barcode
    assert "Demo Customer" not in response.text
    saved = db.get(Purchase, receipt["id"])
    assert saved.signature_name == "Demo Customer"

    receipt_url = url + str(receipt["id"])
    assert client.get(receipt_url, headers=cashier).json() == receipt
    assert client.get(receipt_url, headers=manager).json() == receipt
    assert client.get(receipt_url, headers=collector).status_code == 404
    assert client.post(url, json=payload, headers=cashier).json() == receipt
    assert client.post(url, json={**payload, "signature_name": "Other Customer"}, headers=cashier).status_code == 409
    assert client.post(url, json=checkout_payload((second, "18.25")), headers=cashier).status_code == 409
    assert db.scalar(select(func.count(Purchase.id))) == 1
    assert db.scalar(select(func.count(PurchaseItem.id))) == 2

    today = datetime.now(timezone.utc).date()
    query = f"?start={today}&end={today}"
    audit = client.get("/api/reports/audit" + query, headers=manager).json()["events"]
    events = [entry for entry in audit if entry["action"] == "create_purchase"]
    assert [entry["resource_id"] for entry in events] == [receipt["id"]]
    assert "Demo Customer" not in str(audit)
    assert client.get("/api/reports/financial" + query, headers=manager).json()["payment_count"] == 0


def test_checkout_validation_does_not_persist_incomplete_purchase(client, db, sign_in):
    run_id = create_run(db, "Demo assay")
    manager = sign_in()
    url = "/api/purchases/"
    payload = checkout_payload((run_id, "12.35"))
    for patch in (
        {"signature_name": " "}, {"signature_confirmed": False},
        {"method": "unsupported"}, {"items": payload["items"] * 2},
        {"items": [{"run_id": run_id, "amount": "5.001"}]},
        {"card_number": "demo-field-rejected"},
    ):
        assert client.post(url, json={**payload, **patch}, headers=manager).status_code == 422
    unknown = checkout_payload((run_id, "12.35"), (999999, "8.00"))
    assert client.post(url, json=unknown, headers=manager).status_code == 404
    assert db.scalar(select(func.count(Purchase.id))) == 0
