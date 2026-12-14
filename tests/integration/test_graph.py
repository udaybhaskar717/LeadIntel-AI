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
from app.agents.lead_qualification.schemas import (
    LeadExtraction,
    ResponseContext,
)
from app.agents.lead_qualification.state import (
    AgentState,
    create_initial_state,
)
from app.domain.leads.entities import Lead
from app.domain.leads.enums import (
    LeadSource,
    QualificationStatus,
)
from app.domain.leads.rules import QualificationRules


@pytest.fixture
def extractor() -> Mock:
    return Mock(spec=LeadExtractor)


@pytest.fixture
def responder() -> Mock:
    return Mock(spec=LeadResponder)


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
        supported_locations=[
            "Whitefield",
            "Sarjapur",
        ],
        maximum_timeline_days=90,
    )

    return create_initial_state(
        lead=lead,
        rules=rules,
    )

def complete_extraction(
    budget: Decimal = Decimal("8500000"),
) -> LeadExtraction:

    return LeadExtraction(
        requirement="3 BHK apartment",
        budget=budget,
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )


def test_graph_pending_qualification(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(
            content="My budget is ₹85 lakhs."
        )
    ]

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    expected_response = AIMessage(
        content=(
            "What type of property are you looking "
            "for, and which location do you prefer?"
        )
    )

    responder.generate.return_value = expected_response

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    result = graph.invoke(state)

    qualification = result["qualification_result"]
    context = result["response_context"]

    assert qualification.status == (
        QualificationStatus.PENDING
    )

    assert qualification.missing_fields == [
        "requirement",
        "location",
        "timeline_days",
    ]

    assert result["lead"].budget == Decimal("8500000")

    assert isinstance(context, ResponseContext)

    assert context.fields_to_ask == [
        "requirement",
        "location",
    ]

    assert len(result["messages"]) == 2

    assert (
        result["messages"][-1].content
        == expected_response.content
    )

    extractor.extract.assert_called_once()

    responder.generate.assert_called_once_with(
        context
    )


@pytest.mark.parametrize(
    ("budget", "expected_status", "expected_reasons"),
    [
        (
            Decimal("8500000"),
            QualificationStatus.QUALIFIED,
            [],
        ),
        (
            Decimal("3000000"),
            QualificationStatus.UNQUALIFIED,
            ["budget_below_minimum"],
        ),
    ],
)
def test_graph_completed_qualification(
    budget: Decimal,
    expected_status: QualificationStatus,
    expected_reasons: list[str],
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(
            content="I have shared my requirements."
        )
    ]

    extractor.extract.return_value = complete_extraction(
        budget=budget
    )

    expected_response = AIMessage(
        content="Thank you for sharing your requirements."
    )

    responder.generate.return_value = expected_response

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    result = graph.invoke(state)

    qualification = result["qualification_result"]
    context = result["response_context"]

    assert qualification.status == expected_status

    assert qualification.reasons == expected_reasons

    assert qualification.missing_fields == []

    assert result["lead"].budget == budget

    assert context.qualification.status == expected_status

    assert context.qualification.reasons == expected_reasons

    assert context.fields_to_ask == []

    assert len(result["messages"]) == 2

    assert (
        result["messages"][-1].content
        == expected_response.content
    )

    responder.generate.assert_called_once_with(
        context
    )

def test_graph_preserves_existing_information(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["lead"] = Lead.model_validate(
        {
            **state["lead"].model_dump(),
            "requirement": "3 BHK apartment",
            "budget": Decimal("8500000"),
            "currency": "INR",
            "location": "Whitefield",
            "timeline_days": 60,
        }
    )

    original_lead = state["lead"].model_dump()

    state["messages"] = [
        HumanMessage(content="Thank you.")
    ]

    extractor.extract.return_value = LeadExtraction()

    responder.generate.return_value = AIMessage(
        content="You are welcome!"
    )

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    result = graph.invoke(state)

    assert result["lead"].model_dump() == original_lead

    assert result["qualification_result"].status == (
        QualificationStatus.QUALIFIED
    )

    assert result["response_context"].fields_to_ask == []

    assert len(result["messages"]) == 2

    assert result["messages"][-1].content == (
        "You are welcome!"
    )

def test_graph_extraction_failure(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(content="My budget is ₹85 lakhs.")
    ]

    original_lead = state["lead"].model_dump()

    extractor.extract.side_effect = ExtractionError(
        "Extraction failed"
    )

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    with pytest.raises(
        ExtractionError,
        match="Extraction failed",
    ):

        graph.invoke(state)

    assert state["lead"].model_dump() == original_lead

    assert state["qualification_result"] is None

    assert state["response_context"] is None

    assert len(state["messages"]) == 1

    responder.generate.assert_not_called()

def test_graph_response_generation_fallback(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(
            content="My budget is ₹85 lakhs."
        )
    ]

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    responder.generate.side_effect = (
        ResponseGenerationError(
            "Response model unavailable"
        )
    )

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    result = graph.invoke(state)

    assert result["lead"].budget == Decimal("8500000")

    assert result["lead"].currency == "INR"

    assert result["qualification_result"].status == (
        QualificationStatus.PENDING
    )

    assert result["response_context"].fields_to_ask == [
        "requirement",
        "location",
    ]

    assert len(result["messages"]) == 2

    response = result["messages"][-1]

    assert isinstance(response, AIMessage)

    assert isinstance(response.content, str)

    assert "type of property" in response.content

    assert "location" in response.content

    assert "budget" not in response.content.lower()

    assert response.content.count("?") == 2

    responder.generate.assert_called_once()
def test_graph_execution_order(
    extractor: Mock,
    responder: Mock,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(
            content="My budget is ₹85 lakhs."
        )
    ]

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    responder.generate.return_value = AIMessage(
        content="Which property type do you prefer?"
    )

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
    )

    updates = list(
        graph.stream(
            state,
            stream_mode="updates",
        )
    )

    executed_nodes = [
        node_name
        for update in updates
        for node_name in update
    ]

    assert executed_nodes == [
        "extract_information",
        "update_lead",
        "evaluate_qualification",
        "prepare_response_context",
        "generate_response",
    ]

    extractor.extract.assert_called_once()

    responder.generate.assert_called_once()


