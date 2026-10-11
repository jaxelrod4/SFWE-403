import enum


class UserRole(str, enum.Enum):
    manager = "manager"
    collector = "collector"
    technician = "technician"
    cashier = "cashier"
    patient = "patient"
    provider = "provider"