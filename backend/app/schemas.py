from datetime import date
from pydantic import BaseModel, ConfigDict
from app.db.enums import UserRole

class PatientCreate(BaseModel):          
    name: str
    date_of_birth: date
    email: str
    insurance_provider: str
    insurance_policy: str
    



class UserAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: UserRole
    is_active: bool
    date_of_birth: date
    phone_number: int
    name: str
    
    
class PatientOut(BaseModel):            
    model_config = ConfigDict(from_attributes=True)   
    id: int
    name: str
    date_of_birth: date
    email: str | None = None
    insurance_provider: str | None = None
    user_account: UserAccountOut | None = None
    

