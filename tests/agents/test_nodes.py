from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.nodes import LeadQualificationNodes
from app.agents.lead_qualification.schemas import LeadExtraction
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
def extractor() -> Mock:
    return Mock(spec=LeadExtractor)


@pytest.fixture
def nodes(extractor: Mock) -> LeadQualificationNodes:
    return LeadQualificationNodes(extractor)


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


def test_extract_information(
    nodes: LeadQualificationNodes,
    extractor: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    expected = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    extractor.extract.return_value = expected

    result = nodes.extract_information(state)

    assert result["extracted_information"] == expected

    extractor.extract.assert_called_once_with(state["messages"])


def test_update_new_lead(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["extracted_information"] = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    result = nodes.update_lead(state)

    updated_lead = result["lead"]

    assert updated_lead.budget == Decimal("8500000")
    assert updated_lead.currency == "INR"
    assert updated_lead.id == state["lead"].id

    # Verify original state was not mutated
    assert state["lead"].budget is None


def test_update_budget_correction(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["lead"].budget = Decimal("5000000")
    state["lead"].currency = "INR"

    state["extracted_information"] = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    result = nodes.update_lead(state)

    assert result["lead"].budget == Decimal("8500000")

    assert state["lead"].budget == Decimal("5000000")


def test_preserve_existing_information(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["lead"].requirement = "3 BHK apartment"
    state["lead"].location = "Whitefield"

    state["extracted_information"] = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    result = nodes.update_lead(state)

    updated_lead = result["lead"]

    assert updated_lead.requirement == "3 BHK apartment"
    assert updated_lead.location == "Whitefield"
    assert updated_lead.budget == Decimal("8500000")


def test_empty_extraction(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["extracted_information"] = LeadExtraction()

    result = nodes.update_lead(state)

    assert result["lead"] == state["lead"]


def test_missing_extraction(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["extracted_information"] = None

    with pytest.raises(
        ValueError,
        match="Extracted information is missing",
    ):
        nodes.update_lead(state)


def test_evaluate_qualification(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["lead"].budget = Decimal("8500000")
    state["lead"].currency = "INR"

    result = nodes.evaluate_qualification(state)

    qualification = result["qualification_result"]

    assert qualification.status == QualificationStatus.PENDING

    assert set(qualification.missing_fields) == {
        "requirement",
        "location",
        "timeline_days",
    }

    assert qualification.reasons == []


def test_ask_missing_information(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["qualification_result"] = QualificationResult(
        status=QualificationStatus.PENDING,
        missing_fields=["budget", "location"],
    )

    result = nodes.ask_missing_information(state)

    messages = result["messages"]

    assert len(messages) == 1
    assert isinstance(messages[0], AIMessage)

    content = str(messages[0].content).lower()

    assert "budget" in content
    assert "location" in content
    assert "purchase" not in content


def test_qualified_response(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["qualification_result"] = QualificationResult(
        status=QualificationStatus.QUALIFIED,
    )

    result = nodes.qualified_response(state)

    messages = result["messages"]

    assert len(messages) == 1
    assert isinstance(messages[0], AIMessage)

    assert "match our current" in str(messages[0].content)


def test_unqualified_response(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["qualification_result"] = QualificationResult(
        status=QualificationStatus.UNQUALIFIED,
        reasons=["budget_below_minimum"],
    )

    result = nodes.unqualified_response(state)

    messages = result["messages"]

    assert len(messages) == 1
    assert isinstance(messages[0], AIMessage)

    assert "do not match" in str(messages[0].content)
