import enum


class UserRole(str, enum.Enum):
    manager = "manager"
    collector = "collector"
    technician = "technician"
    cashier = "cashier"
    patient = "patient"
    provider = "provider"


class NotificationType(str, enum.Enum):
    low_inventory = "low_inventory"
    stock_expiring = "stock_expiring"

class SampleType(str, enum.Enum):
    blood = "blood"
    urine = "urine"
    tissue = "tissue"
    
