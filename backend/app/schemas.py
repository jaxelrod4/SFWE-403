from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.db.enums import UserRole, NotificationType, SampleType
from decimal import Decimal

class PatientCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str
    address: str
    date_of_birth: date
    email: str | None = None
    insurance_provider: str | None = None
    insurance_policy: str | None = None
    phone_number: str

    @field_validator("name", "address", "phone_number")
    @classmethod
    def required_text(cls, value: str) -> str:
        if not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("date_of_birth")
    @classmethod
    def valid_birth_date(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = None
    address: str | None = None
    date_of_birth: date | None = None
    email: str | None = None
    insurance_provider: str | None = None
    insurance_policy: str | None = None
    phone_number: str | None = None

    @field_validator("name", "address", "phone_number")
    @classmethod
    def required_text(cls, value: str | None) -> str:
        if value is None or not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("date_of_birth")
    @classmethod
    def valid_birth_date(cls, value: date | None) -> date:
        if value is None:
            raise ValueError("Date of birth cannot be null")
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value

class PasswordInput(BaseModel):
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: str) -> str:
        if not value.strip() or len(value.encode("utf-8")) > 72:
            raise ValueError("Password must contain text and be at most 72 UTF-8 bytes")
        return value


class AccountCreate(PasswordInput):
    email: str = Field(min_length=3)
    role: UserRole

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if value.count("@") != 1 or not all(value.split("@")) or any(c.isspace() for c in value):
            raise ValueError("Enter a valid email address")
        return value

class PatientAccountCreate(PatientCreate):
    user_account: AccountCreate | None = None

    @field_validator("user_account")
    @classmethod
    def patient_role(cls, value: AccountCreate | None) -> AccountCreate | None:
        if value is not None and value.role != UserRole.patient:
            raise ValueError("A patient login must use the patient role")
        return value


class UserAccountSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: UserRole 
    
class PatientSummary(BaseModel):            
    model_config = ConfigDict(from_attributes=True)   
    id: int
    name: str
    address: str | None = None
    date_of_birth: date
    phone_number: str
    email: str | None = None
    insurance_provider: str | None = None
    insurance_policy: str | None = None
    
class StaffSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    date_of_birth: date
    phone_number: str

class NotificationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    msg: str
    notification_type: NotificationType
    created_at: datetime
    is_read: bool
    user_id: int

class UserAccountOut(UserAccountSummary):
    patient: PatientSummary | None = None
    staff: StaffSummary | None = None
    notifications: list[NotificationSummary] = []

class PatientOut(PatientSummary):
    user_account: UserAccountSummary| None = None

class StaffAccountCreate(BaseModel):
    name: str
    date_of_birth: date
    phone_number: str
    user_account: AccountCreate
    
class StaffOut(StaffSummary):
    user_account: UserAccountSummary

class LaboratoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    address: str
    phone_number: str
    email: str

    @field_validator("name", "address", "phone_number")
    @classmethod
    def required_text(cls, value: str) -> str:
        if not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if value.count("@") != 1 or not all(value.split("@")) or any(c.isspace() for c in value):
            raise ValueError("Enter a valid email address")
        return value

class LaboratoryUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = None
    address: str | None = None
    phone_number: str | None = None
    email: str | None = None

    @field_validator("name", "address", "phone_number")
    @classmethod
    def required_text(cls, value: str | None) -> str:
        if value is None or not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Email cannot be null")
        return LaboratoryCreate.valid_email(value)

class LaboratoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    address: str
    phone_number: str
    email: str

class NotificationOut(NotificationSummary):
    user_account:  UserAccountSummary
    
class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=1024)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    password_change_required: bool


class PasswordChange(PasswordInput):
    current_password: str = Field(min_length=1, max_length=1024)
    

class InventoryItemCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(max_length=100)
    unit: str = Field(max_length=20)
    expiration_date: date | None = None

    max_quantity: int = Field(gt=0)
    @field_validator("name", "unit")
    @classmethod
    def required_text(cls, value: str) -> str:
        if not value:
            raise ValueError("Must not be blank")
        return value
    
class InventoryReceive(BaseModel):
    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )
    expiration_date: date | None = None

class InventoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    unit: str
    quantity: Decimal
    expiration_date: date | None = None

    max_quantity: int 

class PatientRecordCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    patient_id: int = Field(gt=0)
    test_type: str = Field(min_length=1)
    test_date: date
    result: str | None = None
    status: str = Field(default="Pending", min_length=1)

    physician_id: int | None = Field(default=None, gt=0)

    sample_id: str | None = Field(default=None, min_length=1)
    sample_type: str | None = Field(default=None, min_length=1)
    collection_date: date | None = None

    insurance_provider: str | None = Field(default=None, min_length=1)
    insurance_policy: str | None = Field(default=None, min_length=1)


class PatientRecordUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    test_type: str | None = Field(default=None, min_length=1)
    test_date: date | None = None
    result: str | None = None
    status: str | None = Field(default=None, min_length=1)

    physician_id: int | None = Field(default=None, gt=0)

    sample_id: str | None = Field(default=None, min_length=1)
    sample_type: str | None = Field(default=None, min_length=1)
    collection_date: date | None = None

    insurance_provider: str | None = Field(default=None, min_length=1)
    insurance_policy: str | None = Field(default=None, min_length=1)

    @field_validator("test_type", "test_date", "status")
    @classmethod
    def required_fields_not_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class PatientRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    test_type: str
    test_date: date
    result: str | None = None
    status: str

    physician_id: int | None = None

    sample_id: str | None = None
    sample_type: str | None = None
    collection_date: date | None = None

    insurance_provider: str | None = None
    insurance_policy: str | None = None


class InventoryRemove(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )
    reason: str = Field(min_length=1, max_length=500)


class InventoryTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inventory_item_id: int
    transaction_type: str
    quantity: Decimal
    reason: str
    user_id: int
    created_at: datetime


class LabTestMaterialInput(BaseModel):
    inventory_item_id: int = Field(gt=0)
    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )


class LabTestDefinitionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    materials: list[LabTestMaterialInput] = Field(min_length=1)

    @field_validator("materials")
    @classmethod
    def unique_materials(cls, materials):
        item_ids = [material.inventory_item_id for material in materials]

        if len(item_ids) != len(set(item_ids)):
            raise ValueError("List each inventory item only once")

        return materials


class LabTestDefinitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class LabTestRunCreate(BaseModel):
    test_definition_id: int = Field(gt=0)


class LabTestRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    test_definition_id: int
    status: str
    started_by_user_id: int | None
    started_at: datetime | None


class LabTestConsumptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    test_run_id: int
    inventory_item_id: int
    quantity: Decimal
    created_at: datetime


class ReagentAvailabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    unit: str
    quantity: Decimal
    expiration_date: date | None = None
    is_expired: bool
    is_available: bool


class SupplyOrderCreate(BaseModel):
    inventory_item_id: int = Field(gt=0)
    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )


class SupplyOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inventory_item_id: int
    quantity: Decimal
    status: str
    ordered_by_user_id: int
    created_at: datetime

class PhysicianCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    clinic: str | None = Field(default=None, max_length=200)
    phone_number: str | None = Field(default=None, max_length=30)
    user_id: int | None = Field(default=None, gt=0)


class PhysicianResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    clinic: str | None
    phone_number: str | None
    user_id: int | None

class PhysicianTestOrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    patient_id: int = Field(gt=0)
    physician_id: int = Field(gt=0)
    test_definition_ids: list[int] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("test_definition_ids")
    @classmethod
    def valid_test_ids(cls, values: list[int]) -> list[int]:
        if any(value <= 0 for value in values):
            raise ValueError("Test IDs must be positive")

        if len(values) != len(set(values)):
            raise ValueError("Select each test only once")

        return values


class PhysicianTestOrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    test_definition_id: int
    test_run_id: int


class PhysicianTestOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: int
    physician_id: int | None
    provider_id: int | None
    entered_by_user_id: int
    source: str
    notes: str | None
    created_at: datetime
    items: list[PhysicianTestOrderItemResponse]


class SampleCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    patient_id: int = Field(gt=0)
    test_run_id: int | None = Field(default=None, gt=0)
    sample_type: SampleType
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    units: str = Field(min_length=1, max_length=20)


class SampleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    barcode: str
    barcode_printed: bool
    patient_id: int
    test_run_id: int | None
    sample_type: SampleType
    amount: Decimal
    units: str
    collected_by_user_id: int
    collected_at: datetime


class SampleHistoryOut(SampleResponse):
    barcode: str | None = None
    test_name: str | None = None
    test_status: str | None = None
    started_at: datetime | None = None


class PatientLabHistoryOut(BaseModel):
    patient_id: int
    samples: list[SampleHistoryOut]
    test_records: list[PatientRecordOut]