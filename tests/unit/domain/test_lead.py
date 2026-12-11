from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource, LeadStatus


def test_create_lead() -> None:
    lead = Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
    )
    assert lead.id is not None
    assert lead.status == LeadStatus.NEW
    assert lead.budget is None
    assert lead.requirement is None


def test_create_lead_with_budget() -> None:
    lead = Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
        budget=Decimal("9000000"),
        currency="INR",
    )

    assert lead.budget == Decimal("9000000")
    assert lead.currency == "INR"


def test_negative_budget_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Lead(
            business_id=uuid4(),
            customer_id=uuid4(),
            source=LeadSource.WEBSITE,
            budget=Decimal("-100"),
        )


def test_negative_timeline_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Lead(
            business_id=uuid4(),
            customer_id=uuid4(),
            source=LeadSource.WEBSITE,
            timeline_days=-1,
        )
