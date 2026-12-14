from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.leads.enums import QualificationStatus


class LeadExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement: str | None = Field(
        default=None,
        description=("Property requirement explicity statedby the customer"),
    )

    budget: Decimal | None = Field(
        default=None,
        ge=0,
        description=(
            "customer budget expressed as an absolute"
            "numeric amount. Convert lakhs into crores"
            "into their numeric equivalents"
        ),
    )

    currency: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{3}$",
        description=(
            "Three-letter currency code, such as INR or USD. "
            "Do not assume an unspecified currency."
        ),
    )

    location: str | None = Field(
        default=None, description=("Preferred property location.")
    )

    timeline_days: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Expected purchase timeline in days"
            "Use 7 days per week and approximateky"
            " 30 days per month"
        ),
    )

class ConversationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["human","ai"]
    content: str

class LeadInformation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement: str |None = None
    budget: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{3}$"
    )
    location: str | None = None
    timeline_days: int | None = Field(default=None, ge=0)   

LeadField = Literal["requirement", "budget", "currency", "location", "timeline_days"]

class QualificationContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: QualificationStatus
    missing_fields: list[LeadField] = Field(
        default_factory= list
    )

    reasons: list[str] = Field(
        default_factory= list
    )


class ResponseContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_history: list[ConversationMessage]
    current_message: str
    lead_information: LeadInformation
    qualification: QualificationContext
    fields_to_ask: list[LeadField]
