from decimal import Decimal
from uuid import uuid4

import pytest

from app.agents.lead_qualification.routing import route_qualification
from app.agents.lead_qualification.state import (
    AgentState,
    create_initial_state,
)
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource, QualificationStatus
from app.domain.leads.rules import (
    QualificationResult,
    QualificationRules,
)


@pytest.fixture
def state() -> AgentState:

    lead = Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
    )

    rules = QualificationRules(
        minimum_budget=Decimal("5000000"),
        currency="INR",
        supported_locations=["Whitefield", "Sarjapur"],
        maximum_timeline_days=90,
    )

    return create_initial_state(lead, rules)


@pytest.mark.parametrize(
    "status, expected_node",
    [
        (
            QualificationStatus.PENDING,
            "ask_missing_information",
        ),
        (
            QualificationStatus.QUALIFIED,
            "qualified_response",
        ),
        (
            QualificationStatus.UNQUALIFIED,
            "unqualified_response",
        ),
    ],
)
def test_route_qualification(
    state: AgentState,
    status: QualificationStatus,
    expected_node: str,
) -> None:

    state["qualification_result"] = QualificationResult(
        status=status,
    )

    result = route_qualification(state)

    assert result == expected_node


def test_route_missing_qualification(
    state: AgentState,
) -> None:

    state["qualification_result"] = None

    with pytest.raises(
        ValueError,
        match="Qualification result is missing",
    ):
        route_qualification(state)
