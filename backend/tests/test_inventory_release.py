from datetime import date, timedelta

from sqlalchemy import create_engine, inspect, text

from app.db import models
from app.services.inventory_service import check_expiring_items


def create_item(client, headers, **changes):
    body = {"name": "Demo reagent", "unit": "mL", "max_quantity": 100, **changes}
    response = client.post("/api/inventory/", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_new_material_requires_capacity(client, sign_in):
    response = client.post("/api/inventory/", json={"name": "Reagent", "unit": "mL"}, headers=sign_in())
    assert response.status_code == 422


def test_order_does_not_receive_stock(client, sign_in):
    headers = sign_in()
    item = create_item(client, headers)
    order = client.post("/api/inventory/orders", json={"inventory_item_id": item, "quantity": "25"}, headers=headers)
    assert order.status_code == 201, order.text
    assert order.json()["status"] == "ordered"
    assert float(client.get("/api/inventory/", headers=headers).json()[0]["quantity"]) == 0


def test_expired_stock_is_unavailable_and_cannot_start_run(client, sign_in):
    headers = sign_in()
    item = create_item(client, headers, expiration_date=str(date.today() - timedelta(days=1)))
    assert client.post(f"/api/inventory/{item}/receive", json={"quantity": "20"}, headers=headers).status_code == 200
    availability = client.get("/api/inventory/availability", headers=headers).json()[0]
    assert availability["is_expired"] is True
    assert availability["is_available"] is False
    definition = client.post("/api/lab-tests/definitions", json={"name": "Expired assay", "materials": [{"inventory_item_id": item, "quantity": "1"}]}, headers=headers)
    run = client.post("/api/lab-tests/runs", json={"test_definition_id": definition.json()["id"]}, headers=headers).json()
    assert client.post(f"/api/lab-tests/runs/{run['id']}/start", headers=headers).status_code == 400
    assert client.get(f"/api/lab-tests/runs/{run['id']}", headers=headers).json()["status"] == "pending"
    assert float(client.get("/api/inventory/", headers=headers).json()[0]["quantity"]) == 20


def test_removal_crossing_threshold_creates_manager_message(client, sign_in):
    headers = sign_in()
    item = create_item(client, headers)
    client.post(f"/api/inventory/{item}/receive", json={"quantity": "20"}, headers=headers)
    result = client.post(f"/api/inventory/{item}/remove", json={"quantity": "2", "reason": "Damaged"}, headers=headers)
    assert result.status_code == 200, result.text
    manager_id = client.get("/api/auth/me", headers=headers).json()["id"]
    messages = client.get(f"/api/accounts/{manager_id}", headers=headers).json()["notifications"]
    assert any(message["notification_type"] == "low_inventory" for message in messages)
    client.post(f"/api/inventory/{item}/remove", json={"quantity": "1", "reason": "Damaged"}, headers=headers)
    assert len(client.get(f"/api/accounts/{manager_id}", headers=headers).json()["notifications"]) == len(messages)


def test_expiry_warning_and_replacement_date_reset(client, sign_in, db):
    headers = sign_in()
    item_id = create_item(client, headers, expiration_date=str(date.today() + timedelta(days=5)))
    check_expiring_items(db)
    assert db.get(models.InventoryItem, item_id).expiry_notified
    manager_id = client.get("/api/auth/me", headers=headers).json()["id"]
    messages = client.get(f"/api/accounts/{manager_id}", headers=headers).json()["notifications"]
    assert any(message["notification_type"] == "stock_expiring" for message in messages)
    result = client.post(f"/api/inventory/{item_id}/receive", json={"quantity": "5", "expiration_date": str(date.today() + timedelta(days=90))}, headers=headers)
    assert result.status_code == 200
    db.expire_all()
    assert db.get(models.InventoryItem, item_id).expiry_notified is False


def test_inventory_routes_reject_non_manager(client, sign_in):
    headers = sign_in("technician")
    assert client.get("/api/inventory/availability", headers=headers).status_code == 403
    assert client.post("/api/inventory/orders", json={"inventory_item_id": 1, "quantity": "5"}, headers=headers).status_code == 403


def test_inventory_migration_keeps_existing_quantity(tmp_path, monkeypatch):
    from app import migrate
    engine = create_engine("sqlite:///" + str(tmp_path / "old.db"))
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE inventory_items (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, unit VARCHAR NOT NULL, quantity NUMERIC NOT NULL)"))
        connection.execute(text("INSERT INTO inventory_items VALUES (1, 'Existing reagent', 'mL', 27)"))
    monkeypatch.setattr(migrate, "engine", engine)
    migrate.migrate()
    migrate.migrate()  # A second run must be safe.
    columns = {column["name"] for column in inspect(engine).get_columns("inventory_items")}
    assert {"max_quantity", "expiration_date", "expiry_notified"} <= columns
    with engine.connect() as connection:
        row = connection.execute(text("SELECT quantity, max_quantity, expiry_notified FROM inventory_items")).one()
        assert tuple(row) == (27, 100, 0)
    engine.dispose()
