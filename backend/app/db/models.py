from sqlalchemy import Column, Integer, String, Date, DateTime, Boolean, Enum, ForeignKey, Numeric, CheckConstraint, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.db.database import Base
from app.db.enums import UserRole, NotificationType, SampleType


class UserAccount(Base):
    __tablename__ = "user_accounts"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    password_hash = Column(String, nullable=False)
    failed_login_attempts = Column(Integer, default=0)
    password_change_required = Column(Boolean, nullable=False, default=True)
    patient = relationship("Patient", back_populates="user_account", uselist=False)
    provider = relationship("Provider", back_populates="user_account", uselist=False)
    staff = relationship("Staff", back_populates="user_account", uselist=False)
    notifications = relationship("Notification", back_populates="user_account", cascade="all, delete-orphan")


class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("user_accounts.id"), unique=True, nullable=True)
    name = Column(String, nullable=False)
    address = Column(String, nullable=True)  # Older records may not have an address yet.
    insurance_provider = Column(String)
    insurance_policy = Column(String)
    email = Column(String, nullable=True)
    date_of_birth = Column(Date, nullable=False)
    phone_number = Column(String)
    user_account = relationship("UserAccount", back_populates="patient")
    records = relationship("PatientRecord", back_populates="patient")
    samples = relationship("Sample", back_populates="patient")

class PatientRecord(Base):
    __tablename__ = "patient_records"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)

    test_type = Column(String, nullable=False)
    test_date = Column(Date, nullable=False)
    result = Column(String, nullable=True)
    status = Column(String, nullable=False, default="Pending")

    physician_id = Column(Integer, ForeignKey("physicians.id"), nullable=True)

    sample_id = Column(String, nullable=True)
    sample_type = Column(String, nullable=True)
    collection_date = Column(Date, nullable=True)

    insurance_provider = Column(String, nullable=True)
    insurance_policy = Column(String, nullable=True)

    is_deleted = Column(Boolean, nullable=False, default=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    patient = relationship("Patient", back_populates="records")
    physician = relationship("Physician")
    

class Provider(Base):
    __tablename__ = "providers"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("user_accounts.id"), unique=True, nullable=True)
    name = Column(String)
    clinic = Column(String)
    clinic_phone_number = Column(Integer)
    phone_number = Column(String)
    user_account = relationship("UserAccount", back_populates="provider")

class Staff(Base):
    __tablename__ = "staff"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("user_accounts.id"), unique=True, nullable=False)
    name = Column(String, nullable=False)
    date_of_birth = Column(Date, nullable=False)
    phone_number = Column(String, nullable=False)
    user_account = relationship("UserAccount", back_populates="staff")

class Laboratory(Base):
    __tablename__ = "laboratories"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    address = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)
    email = Column(String, nullable=False)

class LoginSession(Base):
    __tablename__ = "login_sessions"
    id = Column(Integer, primary_key=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(ForeignKey("user_accounts.id"), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    user_account = relationship("UserAccount")


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    unit = Column(String, nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False, default=0, server_default="0")
    max_quantity = Column(Integer, nullable=False)
    expiration_date = Column(Date, nullable=True)
    expiry_notified = Column(Boolean, nullable=False, default=False)
    __table_args__ = (CheckConstraint(
        "quantity >= 0", name ="ck_inventory_quantity_nonnegative"
    ),
)
    
class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id = Column(Integer, primary_key=True)

    inventory_item_id = Column(
        ForeignKey("inventory_items.id"),
        nullable=False,
        index=True
    )

    transaction_type = Column(String(30), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    reason = Column(String(500), nullable=False)

    user_id = Column(
        ForeignKey("user_accounts.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_inventory_transaction_quantity_positive"
        ),
    )

class LabTestDefinition(Base):
    __tablename__ = "lab_test_definitions"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)


class LabTestMaterial(Base):
    __tablename__ = "lab_test_materials"

    id = Column(Integer, primary_key=True)

    test_definition_id = Column(
        ForeignKey("lab_test_definitions.id"),
        nullable=False,
        index=True
    )
    inventory_item_id = Column(
        ForeignKey("inventory_items.id"),
        nullable=False
    )
    quantity = Column(Numeric(12, 3), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "test_definition_id",
            "inventory_item_id",
            name="uq_lab_test_material"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_lab_test_material_quantity"
        ),
    )


class LabTestRun(Base):
    __tablename__ = "lab_test_runs"

    id = Column(Integer, primary_key=True)

    test_definition_id = Column(
        ForeignKey("lab_test_definitions.id"),
        nullable=False
    )

    status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending"
    )

    started_by_user_id = Column(
        ForeignKey("user_accounts.id"),
        nullable=True
    )

    started_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'started')",
            name="ck_lab_test_run_status"
        ),
    )
    sample = relationship("Sample", back_populates="test_run", uselist=False)


class LabTestConsumption(Base):
    __tablename__ = "lab_test_consumption"

    id = Column(Integer, primary_key=True)

    test_run_id = Column(
        ForeignKey("lab_test_runs.id"),
        nullable=False,
        index=True
    )

    inventory_item_id = Column(
        ForeignKey("inventory_items.id"),
        nullable=False
    )

    quantity = Column(Numeric(12, 3), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "test_run_id",
            "inventory_item_id",
            name="uq_lab_test_consumption"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_lab_test_consumption_quantity"
        ),
    )

class SupplyOrder(Base):
    __tablename__ = "supply_orders"

    id = Column(Integer, primary_key=True)

    inventory_item_id = Column(
        ForeignKey("inventory_items.id"),
        nullable=False,
        index=True
    )

    quantity = Column(Numeric(12, 3), nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="ordered",
        server_default="ordered"
    )

    ordered_by_user_id = Column(
        ForeignKey("user_accounts.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_supply_order_quantity_positive"
        ),
    )

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    msg = Column(String, nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    is_read = Column(Boolean, nullable=False, default=False)
    user_id = Column(ForeignKey("user_accounts.id"), nullable=False)
    user_account = relationship("UserAccount", back_populates="notifications")


class Sample(Base):
    __tablename__ ="samples"
    id = Column(Integer, primary_key=True)
    barcode = Column(String(20), unique=True, index=True, nullable=True)
    barcode_printed = Column(Boolean, nullable=False, default=False)
    amount = Column(Numeric(12, 3), nullable=False)
    units = Column(String, nullable=False)
    sample_type = Column(Enum(SampleType), nullable=False)
    patient_id = Column(ForeignKey("patients.id"), nullable=False, index=True)
    test_run_id = Column(ForeignKey("lab_test_runs.id"), nullable=True, unique=True)
    collected_by_user_id = Column(ForeignKey("user_accounts.id"), nullable=False)
    collected_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    patient = relationship("Patient", back_populates="samples")
    test_run = relationship("LabTestRun", back_populates="sample")
    collected_by = relationship("UserAccount")

    
class Physician(Base):
    __tablename__ = "physicians"

    id = Column(Integer, primary_key=True)

    name = Column(String(100), nullable=False)
    clinic = Column(String(200), nullable=True)
    phone_number = Column(String(30), nullable=True)

    user_id = Column(
        ForeignKey("user_accounts.id"),
        unique=True,
        nullable=True
    )

    user_account = relationship("UserAccount")
    
class PhysicianTestOrder(Base):
    __tablename__ = "physician_test_orders"
    id = Column(Integer, primary_key=True)
    patient_id = Column(
        ForeignKey("patients.id"),
        nullable=False,
        index=True)
    # Retained for previously created orders.
    provider_id = Column(
        ForeignKey("providers.id"),
        nullable=True)
    # Used for new physician orders.
    physician_id = Column(
        ForeignKey("physicians.id"),
        nullable=True)
    entered_by_user_id = Column(
        ForeignKey("user_accounts.id"),
        nullable=False)
    source = Column(
        String(20),
        nullable=False,
        default="telephone",
        server_default="telephone")
    notes = Column(String(1000), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False)
    items = relationship(
        "PhysicianTestOrderItem",
        back_populates="order",
        order_by="PhysicianTestOrderItem.id")

class PhysicianTestOrderItem(Base):
    __tablename__ = "physician_test_order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(ForeignKey("physician_test_orders.id"), nullable=False, index=True)
    test_definition_id = Column(ForeignKey("lab_test_definitions.id"), nullable=False)
    test_run_id = Column(ForeignKey("lab_test_runs.id"), nullable=False, unique=True)
    order = relationship("PhysicianTestOrder", back_populates="items")
    
    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "test_definition_id",
            name="uq_physician_order_test"
        ),
    )

# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft the reporting, audit,
# and checkout models that follow.
class OperationalRunResult(Base):
    __tablename__ = "operational_run_results"

    run_id = Column(ForeignKey("lab_test_runs.id"), primary_key=True)
    machine_id = Column(String(80), nullable=False)
    received_at = Column(DateTime(timezone=True), nullable=False, index=True)


class MachineMaintenance(Base):
    __tablename__ = "machine_maintenance"

    id = Column(Integer, primary_key=True)
    machine_id = Column(String(80), nullable=False)
    kind = Column(String(24), nullable=False)
    performed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    downtime_minutes = Column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("downtime_minutes >= 0", name="ck_machine_maintenance_downtime"),
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)
    occurred_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    actor_id = Column(ForeignKey("user_accounts.id"), nullable=True)
    action = Column(String(80), nullable=False)
    method = Column(String(8), nullable=False)
    route = Column(String(200), nullable=False)
    resource_id = Column(Integer, nullable=True)


class TestPayment(Base):
    __tablename__ = "test_payments"

    id = Column(Integer, primary_key=True)
    run_id = Column(ForeignKey("lab_test_runs.id"), nullable=False, unique=True)
    recorded_by_user_id = Column(ForeignKey("user_accounts.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    method = Column(String(10), nullable=False)
    paid_at = Column(DateTime(timezone=True), nullable=False, index=True)

    __table_args__ = (CheckConstraint("amount > 0", name="ck_test_payment_positive"),)


class TestPurchase(Base):
    __tablename__ = "test_purchases"

    id = Column(Integer, primary_key=True)
    request_id = Column(String(36), nullable=False, unique=True)
    recorded_by_user_id = Column(ForeignKey("user_accounts.id"), nullable=False)
    signature_name = Column(String(120), nullable=False)
    method = Column(String(10), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    items = relationship("TestPurchaseItem", order_by="TestPurchaseItem.id")


class TestPurchaseItem(Base):
    __tablename__ = "test_purchase_items"

    id = Column(Integer, primary_key=True)
    purchase_id = Column(ForeignKey("test_purchases.id"), nullable=False, index=True)
    run_id = Column(ForeignKey("lab_test_runs.id"), nullable=False, unique=True)
    test_name = Column(String(100), nullable=False)
    sample_number = Column(String(20), nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)

    __table_args__ = (CheckConstraint("amount > 0", name="ck_test_purchase_item_positive"),)
