from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.leads.entities import Lead
from app.domain.leads.enums import QualificationStatus


class QualificationRules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minimum_budget: Decimal = Field(ge=0)

    currency: str = Field(pattern=r"^[A-Z]{3}$")

    supported_locations: list[str] = Field(default_factory=list)

    maximum_timeline_days: int = Field(ge=0)


class QualificationResult(BaseModel):
    status: QualificationStatus

    missing_fields: list[str] = Field(default_factory=list)

    reasons: list[str] = Field(default_factory=list)


def qualify_lead(
    lead: Lead,
    rules: QualificationRules,
) -> QualificationResult:

    missing_fields = []

    required_fields = [
        "requirement",
        "budget",
        "currency",
        "location",
        "timeline_days",
    ]

    for field in required_fields:
        value = getattr(lead, field)

        if value is None or (isinstance(value, str) and not value.strip()):
            missing_fields.append(field)

    if missing_fields:
        return QualificationResult(
            status=QualificationStatus.PENDING,
            missing_fields=missing_fields,
        )

    reasons = []

    if lead.currency != rules.currency:
        reasons.append("currency_mismatch")

    elif lead.budget is not None and lead.budget < rules.minimum_budget:
        reasons.append("budget_below_minimum")

    supported_locations = {
        location.strip().casefold() for location in rules.supported_locations
    }

    if (
        supported_locations
        and lead.location is not None
        and lead.location.strip().casefold() not in supported_locations
    ):
        reasons.append("unsupported_location")

    if (
        lead.timeline_days is not None
        and lead.timeline_days > rules.maximum_timeline_days
    ):
        reasons.append("timeline_exceeds_limit")

    if reasons:
        return QualificationResult(
            status=QualificationStatus.UNQUALIFIED,
            reasons=reasons,
        )

    return QualificationResult(
        status=QualificationStatus.QUALIFIED,
    )
