from sqlalchemy import Column, Integer, String, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base
from app.db.enums import UserRole


class UserAccount(Base):
    __tablename__ = "user_accounts"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    date_of_birth = Column(Date, nullable=False)
    email = Column(String, unique=True)
    role = Column(Enum(UserRole), nullable=False)
    password_hash = Column(String, nullable=False)
    failed_login_attempts = Column(Integer, default=0)
    phone_number = Column(Integer)
    patient = relationship("Patient", back_populates="user_account", uselist=False)
    provider = relationship("Provider", back_populates="user_account", uselist=False)


class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("user_accounts.id"), unique=True, nullable=True)
    name = Column(String, nullable=False)
    insurance_provider = Column(String)
    insurance_policy = Column(String)
    email = Column(String, nullable=True)
    date_of_birth = Column(Date, nullable=False)
    user_account = relationship("UserAccount", back_populates="patient")


class Provider(Base):
    __tablename__ = "providers"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("user_accounts.id"), unique=True, nullable=True)
    clinic = Column(String)
    clinic_phone_number = Column(Integer)
    user_account = relationship("UserAccount", back_populates="provider")

