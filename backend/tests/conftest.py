import os

# Always isolate the test app from a developer's configured database.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models
from app.db.database import Base, get_db
from app.db.enums import UserRole
from app.main import app
from app.security import hash_password

PASSWORD = "Temporary123!"


@pytest.fixture(scope="session")
def password_hash():
    return hash_password(PASSWORD)


@pytest.fixture
def db(password_hash):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        for role in UserRole:
            session.add(models.UserAccount(
                email=f"{role.value}@example.com", role=role, password_hash=password_hash,
                password_change_required=False,
            ))
        session.commit()
        yield session
    engine.dispose()


@pytest.fixture
def client(db):
    def override_db():
        yield db
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sign_in(client):
    def login(role="manager"):
        response = client.post("/api/auth/login", json={"email": f"{role}@example.com", "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    return login
