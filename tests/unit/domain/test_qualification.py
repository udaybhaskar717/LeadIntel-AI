from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.leads.entities import Lead
from app.domain.leads.enums import (
    LeadSource,
    QualificationStatus,
)
from app.domain.leads.rules import (
    QualificationRules,
    qualify_lead,
)


@pytest.fixture
def rules() -> QualificationRules:
    return QualificationRules(
        minimum_budget=Decimal("5000000"),
        currency="INR",
        supported_locations=[
            "Whitefield",
            "Sarjapur",
        ],
        maximum_timeline_days=90,
    )


@pytest.fixture
def lead() -> Lead:
    return Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
        requirement="3 BHK apartment",
        budget=Decimal("8500000"),
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )


def test_qualified_lead(lead, rules) -> None:
    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.QUALIFIED
    assert result.reasons == []


def test_missing_budget(lead, rules) -> None:
    lead.budget = None

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.PENDING
    assert "budget" in result.missing_fields


def test_insufficient_budget(lead, rules) -> None:
    lead.budget = Decimal("3000000")

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.UNQUALIFIED
    assert "budget_below_minimum" in result.reasons


def test_unsupported_location(lead, rules) -> None:
    lead.location = "Hebbal"

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.UNQUALIFIED
    assert "unsupported_location" in result.reasons


def test_timeline_exceeds_limit(lead, rules) -> None:
    lead.timeline_days = 180

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.UNQUALIFIED
    assert "timeline_exceeds_limit" in result.reasons


def test_currency_mismatch(lead, rules) -> None:
    lead.currency = "USD"

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.UNQUALIFIED
    assert "currency_mismatch" in result.reasons


def test_boundary_values(lead, rules) -> None:
    lead.budget = Decimal("5000000")
    lead.timeline_days = 90

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.QUALIFIED


def test_location_normalization(lead, rules) -> None:
    lead.location = "  whitefield  "

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.QUALIFIED


def test_multiple_rejection_reasons(lead, rules) -> None:
    lead.budget = Decimal("1000000")
    lead.location = "Hebbal"
    lead.timeline_days = 180

    result = qualify_lead(lead, rules)

    assert result.status == QualificationStatus.UNQUALIFIED
    assert len(result.reasons) == 3
