from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.agents.lead_qualification.schemas import LeadInformation
from app.domain.leads.enums import QualificationStatus


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    conversation_id: UUID | None = Field(
        default=None,
        description=(
            "Existing conversation identifier. Omit to start a new conversation."
        ),
    )

    message: str = Field(
        min_length=1,
        max_length=4000,
        strict=True,
        description="Latest customer message.",
    )


class ChatResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    conversation_id: UUID = Field(
        description="Unique conversation identifier.",
    )

    message: str = Field(
        min_length=1,
        strict=True,
        description="Assistant response to the customer.",
    )

    qualification_status: QualificationStatus = Field(
        description="Current lead qualification status.",
    )

    lead_information: LeadInformation
    missing_fields: list[str] = Field(default_factory=list)
    qualification_reasons: list[str] = Field(default_factory=list)
