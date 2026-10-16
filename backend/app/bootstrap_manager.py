"""Provision the first manager locally, with no public registration route."""
from getpass import getpass
from pydantic import ValidationError
from app import schemas
from app.db import models
from app.db.database import SessionLocal
from app.db.enums import UserRole
from app.services.account_service import create_account


def main():
    with SessionLocal() as db:
        if db.query(models.UserAccount).filter_by(role=UserRole.manager).first():
            raise SystemExit("A manager already exists. Use the manager-only account API.")
        email = input("Manager email: ")
        password = getpass("Temporary password (8-72 UTF-8 bytes): ")
        if password != getpass("Confirm password: "):
            raise SystemExit("Passwords do not match.")
        try:
            data = schemas.AccountCreate(email=email, password=password, role=UserRole.manager)
        except ValidationError:
            raise SystemExit("Use a valid email and a password containing text, at least 8 characters and at most 72 UTF-8 bytes.")
        account = create_account(db, data)
        print(f"Created manager account {account.id}. Change the temporary password after login.")


if __name__ == "__main__":
    main()
