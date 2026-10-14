from datetime import date
from pydantic import BaseModel, ConfigDict
from app.db.enums import UserRole

class PatientCreate(BaseModel):          
    name: str
    date_of_birth: date
    email: str | None = None
    insurance_provider: str | None = None
    insurance_policy: str | None = None
    phone_number: str
    

class AccountCreate(BaseModel):
    email: str
    password: str 
    role: UserRole

class UserAccountSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: UserRole
     
    
class PatientSummary(BaseModel):            
    model_config = ConfigDict(from_attributes=True)   
    id: int
    name: str
    date_of_birth: date
    phone_number: str
    email: str | None = None
    insurance_provider: str | None = None
    


class UserAccountOut(UserAccountSummary):
    patient: PatientSummary | None = None

class PatientOut(PatientSummary):
    user_account: UserAccountSummary| None = None
    

