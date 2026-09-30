from sqlalchemy import Column, Integer, String, Date
from app.db.database import Base

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    email = Column(String(150), unique=True)
    insurance_provider = Column(String(150))
    insurance_policy = Column(String(100))