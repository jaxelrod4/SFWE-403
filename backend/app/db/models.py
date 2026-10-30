from sqlalchemy import Column, Integer, String, Date, DateTime, Boolean, Enum, ForeignKey, Numeric, CheckConstraint
from sqlalchemy.orm import relationship
from app.db.database import Base
from app.db.enums import UserRole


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

class PatientRecord(Base):
    __tablename__ = "patient_records"
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    test_type = Column(String, nullable=False)
    test_date = Column(Date, nullable=False)
    result = Column(String, nullable=True)
    status = Column(String, nullable=False, default="Pending")
    is_deleted = Column(Boolean, nullable=False, default=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    patient = relationship("Patient", back_populates="records")
    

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

    __table_args__ = (CheckConstraint(
        "quantity >= 0", name ="ck_inventory_quantity_nonnegative"
    ),
)