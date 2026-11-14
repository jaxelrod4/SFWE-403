"""Add the story fields to an existing database without deleting its data."""
from sqlalchemy import inspect, text
from app.db.database import Base, engine
from app.db import models  # Register tables before create_all.


def migrate():
    with engine.begin() as connection:
        # Create any missing tables before applying column migrations.
        Base.metadata.create_all(bind=connection)

        inspector = inspect(connection)

        if inspector.has_table("user_accounts"):
            columns = {column["name"] for column in inspector.get_columns("user_accounts")}
            if "password_change_required" not in columns:
                connection.execute(text(
                    "ALTER TABLE user_accounts ADD COLUMN password_change_required BOOLEAN NOT NULL DEFAULT TRUE"
                ))

        if inspector.has_table("patients"):
            columns = {column["name"] for column in inspector.get_columns("patients")}
            if "user_id" not in columns:
                connection.execute(text("ALTER TABLE patients ADD COLUMN user_id INTEGER REFERENCES user_accounts(id)"))
                connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_patients_user_id ON patients (user_id)"))
            if "phone_number" not in columns:
                connection.execute(text("ALTER TABLE patients ADD COLUMN phone_number VARCHAR"))
            if "address" not in columns:
                connection.execute(text("ALTER TABLE patients ADD COLUMN address VARCHAR"))

        if inspector.has_table("patient_records"):
            columns = {column["name"] for column in inspector.get_columns("patient_records")}

            if "is_deleted" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN is_deleted BOOLEAN NOT NULL DEFAULT FALSE"
                ))

            if "deleted_at" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN deleted_at TIMESTAMP WITH TIME ZONE"
                ))

            if "physician_id" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records "
                    "ADD COLUMN physician_id INTEGER REFERENCES physicians(id)"
                ))
            else:
                foreign_keys = inspector.get_foreign_keys("patient_records")

                for fk in foreign_keys:
                    if "physician_id" in fk["constrained_columns"]:
                        if fk["referred_table"] != "physicians":
                            raise RuntimeError(
                                "patient_records.physician_id references an older "
                                "table. Existing physician associations must be "
                                "migrated before continuing."
                            )

            if "sample_id" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN sample_id VARCHAR"
                ))

            if "sample_type" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN sample_type VARCHAR"
                ))

            if "collection_date" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN collection_date DATE"
                ))

            if "insurance_provider" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN insurance_provider VARCHAR"
                ))

            if "insurance_policy" not in columns:
                connection.execute(text(
                    "ALTER TABLE patient_records ADD COLUMN insurance_policy VARCHAR"
                ))

        if inspector.has_table("inventory_items"):
            columns = {column["name"] for column in inspector.get_columns("inventory_items")}
            if "max_quantity" not in columns:
                connection.execute(text("ALTER TABLE inventory_items ADD COLUMN max_quantity INTEGER NOT NULL DEFAULT 100"))
            if "expiration_date" not in columns:
                connection.execute(text("ALTER TABLE inventory_items ADD COLUMN expiration_date DATE"))
            if "expiry_notified" not in columns:
                connection.execute(text("ALTER TABLE inventory_items ADD COLUMN expiry_notified BOOLEAN NOT NULL DEFAULT FALSE"))

        if inspector.has_table("physician_test_orders"):
            columns = {
                column["name"]: column
                for column in inspector.get_columns("physician_test_orders")
            }

            if "physician_id" not in columns:
                connection.execute(text(
                    "ALTER TABLE physician_test_orders "
                    "ADD COLUMN physician_id INTEGER "
                    "REFERENCES physicians(id)"
                ))

            if "provider_id" in columns and not columns["provider_id"]["nullable"]:
                connection.execute(text(
                    "ALTER TABLE physician_test_orders "
                    "ALTER COLUMN provider_id DROP NOT NULL"
                ))

if __name__ == "__main__":
    migrate()
    print("CLMS database schema is up to date.")
