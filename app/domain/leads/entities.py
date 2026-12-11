from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.leads.enums import LeadSource, LeadStatus


class Lead(BaseModel):
    model_config = ConfigDict(
        validate_assignment=True,
        extra="forbid",
    )

    id: UUID = Field(default_factory=uuid4)

    business_id: UUID
    customer_id: UUID

    source: LeadSource

    status: LeadStatus = LeadStatus.NEW

    requirement: str | None = None

    budget: Decimal | None = Field(
        default=None,
        ge=0,
    )

    currency: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{3}$",
    )

    location: str | None = None

    timeline_days: int | None = Field(
        default=None,
        ge=0,
    )

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
