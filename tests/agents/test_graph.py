from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import (
    ExtractionError,
    LeadExtractor,
)
from app.agents.lead_qualification.graph import (
    build_lead_qualification_graph,
)
from app.agents.lead_qualification.responder import (
    LeadResponder,
    ResponseGenerationError,
)
from app.agents.lead_qualification.schemas import LeadExtraction
from app.agents.lead_qualification.state import (
    AgentState,
    create_initial_state,
)
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource, QualificationStatus
from app.domain.leads.rules import QualificationRules


@pytest.fixture
def extractor() -> Mock:
    return Mock(spec=LeadExtractor)


@pytest.fixture
def responder() -> Mock:
    mock_responder = Mock(spec=LeadResponder)
    mock_responder.generate.side_effect = ResponseGenerationError("Model unavailable")
    return mock_responder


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


def test_pending_lead_workflow(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    graph = build_lead_qualification_graph(extractor, responder)

    result = graph.invoke(state)

    qualification = result["qualification_result"]

    assert qualification.status == QualificationStatus.PENDING

    assert set(qualification.missing_fields) == {
        "requirement",
        "location",
        "timeline_days",
    }

    assert result["lead"].budget == Decimal("8500000")
    assert result["lead"].currency == "INR"

    assert len(result["messages"]) == 2

    assert isinstance(result["messages"][0], HumanMessage)
    assert isinstance(result["messages"][1], AIMessage)

    response = str(result["messages"][-1].content).lower()

    assert "property" in response
    assert "location" in response
    assert response.count("?") == 2

    extractor.extract.assert_called_once()


def test_qualified_lead_workflow(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    extractor.extract.return_value = LeadExtraction(
        requirement="3 BHK apartment",
        budget=Decimal("8500000"),
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )

    state["messages"] = [
        HumanMessage(
            content=(
                "I want a 3 BHK apartment in Whitefield "
                "with a budget of ₹85 lakhs, "
                "within two months."
            )
        )
    ]

    graph = build_lead_qualification_graph(extractor, responder)

    result = graph.invoke(state)

    qualification = result["qualification_result"]

    assert qualification.status == QualificationStatus.QUALIFIED
    assert qualification.missing_fields == []
    assert qualification.reasons == []

    assert result["lead"].budget == Decimal("8500000")
    assert result["lead"].location == "Whitefield"
    assert result["lead"].timeline_days == 60

    assert len(result["messages"]) == 2
    assert isinstance(result["messages"][-1], AIMessage)

    response = str(result["messages"][-1].content)

    assert "meet our initial qualification criteria" in response
    assert "do not currently meet" not in response

    extractor.extract.assert_called_once()


def test_unqualified_lead_workflow(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    extractor.extract.return_value = LeadExtraction(
        requirement="3 BHK apartment",
        budget=Decimal("3000000"),
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )

    state["messages"] = [
        HumanMessage(
            content=(
                "I want a 3 BHK apartment in Whitefield "
                "with a budget of ₹30 lakhs, "
                "within two months."
            )
        )
    ]

    graph = build_lead_qualification_graph(extractor, responder)

    result = graph.invoke(state)

    qualification = result["qualification_result"]

    assert qualification.status == QualificationStatus.UNQUALIFIED

    assert qualification.missing_fields == []

    assert qualification.reasons == ["budget_below_minimum"]

    assert len(result["messages"]) == 2
    assert isinstance(result["messages"][-1], AIMessage)

    assert "do not currently meet" in str(result["messages"][-1].content)

    extractor.extract.assert_called_once()


def test_preserve_lead_workflow(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["lead"].budget = Decimal("8500000")
    state["lead"].currency = "INR"
    state["lead"].location = "Whitefield"

    original_lead = state["lead"].model_dump()

    extractor.extract.return_value = LeadExtraction()

    state["messages"] = [HumanMessage(content="Thank you!")]

    graph = build_lead_qualification_graph(extractor, responder)

    result = graph.invoke(state)

    assert result["lead"].model_dump() == original_lead

    assert result["qualification_result"].status == QualificationStatus.PENDING

    assert len(result["messages"]) == 2


def test_extraction_failure_workflow(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    extractor.extract.side_effect = ExtractionError("Lead extraction failed")

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    graph = build_lead_qualification_graph(extractor, responder)

    with pytest.raises(
        ExtractionError,
        match="Lead extraction failed",
    ):
        graph.invoke(state)

    extractor.extract.assert_called_once()

    assert state["lead"].budget is None
    assert state["qualification_result"] is None
