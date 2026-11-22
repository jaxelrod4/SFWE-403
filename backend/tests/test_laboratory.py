import pytest


LABORATORY_DATA = {
    "name": "University Clinical Laboratory",
    "address": "123 Laboratory Way, Tucson, AZ 85721",
    "phone_number": "520-555-0100",
    "email": "lab@example.com",
}


def test_laboratory_requires_authentication(client):
    response = client.get("/api/laboratory/")

    assert response.status_code == 401


def test_get_nonexistent_laboratory(client, sign_in):
    headers = sign_in("manager")

    response = client.get("/api/laboratory/", headers=headers)

    assert response.status_code == 404


def test_create_laboratory(client, sign_in):
    headers = sign_in("manager")

    response = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] == 1
    assert data["name"] == LABORATORY_DATA["name"]
    assert data["address"] == LABORATORY_DATA["address"]
    assert data["phone_number"] == LABORATORY_DATA["phone_number"]
    assert data["email"] == LABORATORY_DATA["email"]


def test_get_laboratory(client, sign_in):
    headers = sign_in("manager")

    created = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )
    assert created.status_code == 201

    response = client.get("/api/laboratory/", headers=headers)

    assert response.status_code == 200
    assert response.json() == created.json()


def test_update_laboratory(client, sign_in):
    headers = sign_in("manager")

    created = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )
    assert created.status_code == 201

    update_data = {
        "phone_number": "520-555-0200",
        "email": "updatedlab@example.com",
    }

    response = client.patch(
        "/api/laboratory/", json=update_data, headers=headers
    )

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == created.json()["id"]
    assert data["name"] == LABORATORY_DATA["name"]
    assert data["address"] == LABORATORY_DATA["address"]
    assert data["phone_number"] == update_data["phone_number"]
    assert data["email"] == update_data["email"]

    retrieved = client.get("/api/laboratory/", headers=headers)

    assert retrieved.status_code == 200
    assert retrieved.json() == data


def test_prevent_duplicate_laboratory(client, sign_in):
    headers = sign_in("manager")

    created = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )
    assert created.status_code == 201

    response = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )

    assert response.status_code == 409


@pytest.mark.parametrize("invalid_data", [
    {"name": ""},
    {"address": "   "},
    {"phone_number": ""},
    {"email": "invalid-email"},
    {"name": None},
    {"email": None},
])
def test_invalid_laboratory_information(client, sign_in, invalid_data):
    headers = sign_in("manager")

    created = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )
    assert created.status_code == 201

    response = client.patch(
        "/api/laboratory/", json=invalid_data, headers=headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize("role", [
    "collector",
    "technician",
    "cashier",
    "patient",
    "provider",
])
def test_non_manager_cannot_access_laboratory(client, sign_in, role):
    manager_headers = sign_in("manager")

    created = client.post(
        "/api/laboratory/",
        json=LABORATORY_DATA,
        headers=manager_headers,
    )
    assert created.status_code == 201

    headers = sign_in(role)

    response = client.get("/api/laboratory/", headers=headers)
    assert response.status_code == 403

    response = client.post(
        "/api/laboratory/", json=LABORATORY_DATA, headers=headers
    )
    assert response.status_code == 403

    response = client.patch(
        "/api/laboratory/",
        json={"name": "Unauthorized Update"},
        headers=headers,
    )
    assert response.status_code == 403