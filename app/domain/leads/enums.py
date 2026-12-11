from enum import StrEnum


class LeadStatus(StrEnum):
    NEW = "new"
    COLLECTING_INFORMATION = "collecting_information"
    QUALIFIED = "qualified"
    UNQUALIFIED = "unqualified"
    CONVERTED = "converted"
    CLOSED = "closed"


class LeadSource(StrEnum):
    WEBSITE = "website"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    MANUAL = "manual"
    API = "api"


class QualificationStatus(StrEnum):
    PENDING = "pending"
    QUALIFIED = "qualified"
    UNQUALIFIED = "unqualified"
