from datetime import date
from pydantic import BaseModel, ConfigDict

class PatientCreate(BaseModel):          # what the frontend sends
    name: str
    date_of_birth: date
    email: str
    insurance_provider: str
    insurance_policy: str

class PatientOut(BaseModel):             # what the API returns
    model_config = ConfigDict(from_attributes=True)   # lets it read a SQLAlchemy object
    id: int
    name: str
    date_of_birth: date
    email: str
    insurance_provider: str
    # insurance_policy left out on purpose: not everyone needs to see it