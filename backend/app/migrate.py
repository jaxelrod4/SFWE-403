"""Add the story fields to an existing database without deleting its data."""
from sqlalchemy import inspect, text
from app.db.database import Base, engine
from app.db import models  # Register tables before create_all.


def migrate():
    with engine.begin() as connection:
        inspector = inspect(connection)
        if inspector.has_table("user_accounts"):
            columns = {column["name"] for column in inspector.get_columns("user_accounts")}
            if "password_change_required" not in columns:
                connection.execute(text(
                    "ALTER TABLE user_accounts ADD COLUMN password_change_required BOOLEAN NOT NULL DEFAULT TRUE"
                ))
        if inspector.has_table("patients"):
            columns = {column["name"] for column in inspector.get_columns("patients")}
            if "address" not in columns:
                connection.execute(text("ALTER TABLE patients ADD COLUMN address VARCHAR"))
        Base.metadata.create_all(bind=connection)


if __name__ == "__main__":
    migrate()
    print("CLMS database schema is up to date.")
