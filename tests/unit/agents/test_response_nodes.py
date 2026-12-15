from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.nodes import LeadQualificationNodes
from app.agents.lead_qualification.responder import (
    LeadResponder,
    ResponseGenerationError,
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
from app.domain.leads.rules import (
    QualificationRules,
    qualify_lead,
)


@pytest.fixture
def extractor() -> Mock:
    return Mock(spec=LeadExtractor)


@pytest.fixture
def responder() -> Mock:
    return Mock(spec=LeadResponder)


@pytest.fixture
def nodes(
    extractor: Mock,
    responder: Mock,
) -> LeadQualificationNodes:

    return LeadQualificationNodes(
        extractor=extractor,
        responder=responder,
    )


@pytest.fixture
def state() -> AgentState:

    lead = Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
        budget=Decimal("8500000"),
        currency="INR",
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

    state = create_initial_state(
        lead=lead,
        rules=rules,
    )

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    state["qualification_result"] = qualify_lead(
        lead=lead,
        rules=rules,
    )

    return state


def complete_lead(
    state: AgentState,
    budget: Decimal = Decimal("8500000"),
) -> None:

    state["lead"] = Lead.model_validate(
        {
            **state["lead"].model_dump(),
            "requirement": "3 BHK apartment",
            "budget": budget,
            "location": "Whitefield",
            "timeline_days": 60,
        }
    )

    state["qualification_result"] = qualify_lead(
        lead=state["lead"],
        rules=state["rules"],
    )


def prepare_context(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state.update(nodes.prepare_response_context(state))


def test_prepare_context_separates_history(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["messages"] = [
        HumanMessage(content="Hello"),
        AIMessage(content="How can I help you?"),
        HumanMessage(content="My budget is ₹85 lakhs."),
    ]

    output = nodes.prepare_response_context(state)

    context = output["response_context"]

    assert len(context.conversation_history) == 2

    assert context.conversation_history[0].role == "human"

    assert context.conversation_history[0].content == "Hello"

    assert context.conversation_history[1].role == "ai"

    assert context.current_message == "My budget is ₹85 lakhs."

    assert context.lead_information.budget == Decimal("8500000")


def test_prepare_context_limits_missing_fields(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    context = nodes.prepare_response_context(state)["response_context"]

    assert context.qualification.missing_fields == [
        "requirement",
        "location",
        "timeline_days",
    ]

    assert context.fields_to_ask == [
        "requirement",
        "location",
    ]

    assert len(context.fields_to_ask) == 2


@pytest.mark.parametrize(
    ("budget", "expected_status"),
    [
        (
            Decimal("8500000"),
            QualificationStatus.QUALIFIED,
        ),
        (
            Decimal("3000000"),
            QualificationStatus.UNQUALIFIED,
        ),
    ],
)
def test_prepare_context_completed_qualification(
    budget: Decimal,
    expected_status: QualificationStatus,
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    complete_lead(
        state=state,
        budget=budget,
    )

    context = nodes.prepare_response_context(state)["response_context"]

    assert context.qualification.status == expected_status

    assert context.fields_to_ask == []

    assert context.qualification.missing_fields == []

    if expected_status == QualificationStatus.UNQUALIFIED:
        assert context.qualification.reasons == ["budget_below_minimum"]

    else:
        assert context.qualification.reasons == []


def test_prepare_context_missing_qualification(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["qualification_result"] = None

    with pytest.raises(
        ValueError,
        match="Qualification result is missing",
    ):
        nodes.prepare_response_context(state)


def test_prepare_context_empty_messages(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["messages"] = []

    with pytest.raises(
        ValueError,
        match="Conversation messages are missing",
    ):
        nodes.prepare_response_context(state)


def test_prepare_context_invalid_latest_message(
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    state["messages"] = [AIMessage(content="How can I help you?")]

    with pytest.raises(
        ValueError,
        match="Latest message must be a customer message",
    ):
        nodes.prepare_response_context(state)


def test_prepare_context_does_not_mutate_state(
    nodes: LeadQualificationNodes,
    state: AgentState,
    extractor: Mock,
    responder: Mock,
) -> None:

    original_lead = state["lead"].model_dump()

    original_messages = [message.model_dump() for message in state["messages"]]

    output = nodes.prepare_response_context(state)

    assert state["response_context"] is None

    assert state["lead"].model_dump() == original_lead

    assert [message.model_dump() for message in state["messages"]] == original_messages

    assert output["response_context"] is not None

    extractor.extract.assert_not_called()

    responder.generate.assert_not_called()


def test_generate_response_success(
    nodes: LeadQualificationNodes,
    state: AgentState,
    responder: Mock,
) -> None:

    prepare_context(nodes, state)

    expected_response = AIMessage(
        content=(
            "What type of property are you looking "
            "for, and which location do you prefer?"
        )
    )

    responder.generate.return_value = expected_response

    output = nodes.generate_response(state)

    assert output["messages"] == [expected_response]

    responder.generate.assert_called_once_with(state["response_context"])

    assert len(state["messages"]) == 1


def test_generate_response_pending_fallback(
    nodes: LeadQualificationNodes,
    state: AgentState,
    responder: Mock,
) -> None:

    prepare_context(nodes, state)

    responder.generate.side_effect = ResponseGenerationError("OpenAI request failed")

    output = nodes.generate_response(state)

    response = output["messages"][0].content

    assert isinstance(response, str)

    assert "type of property" in response

    assert "location" in response

    assert "budget" not in response.lower()

    assert "purchase" not in response.lower()

    assert response.count("?") == 2

    responder.generate.assert_called_once()


@pytest.mark.parametrize(
    ("budget", "expected_text"),
    [
        (
            Decimal("8500000"),
            "your requirements meet our initial qualification criteria.",
        ),
        (
            Decimal("3000000"),
            "Your current budget is below our minimum qualification criterion.",
        ),
    ],
)
def test_generate_response_completed_fallback(
    budget: Decimal,
    expected_text: str,
    nodes: LeadQualificationNodes,
    state: AgentState,
    responder: Mock,
) -> None:

    complete_lead(
        state=state,
        budget=budget,
    )

    prepare_context(nodes, state)

    output = nodes.generate_response(state)

    response = output["messages"][0].content

    assert isinstance(response, str)

    assert expected_text in response

    assert "?" not in response

    assert "available properties" not in response.lower()
    responder.generate.assert_not_called()


@pytest.mark.parametrize(
    ("reasons", "expected_explanations"),
    [
        (["budget_below_minimum"], ["Your current budget is below our minimum"]),
        (["currency_mismatch"], ["Your budget currency does not match"]),
        (["unsupported_location"], ["Your preferred location is outside"]),
        (["timeline_exceeds_limit"], ["Your purchase timeline is outside"]),
        (
            ["unsupported_location", "budget_below_minimum", "unknown_reason"],
            ["Your preferred location is outside", "Your current budget is below"],
        ),
        ([], []),
        (["unknown_reason"], []),
    ],
)
def test_unqualified_response_explains_known_reasons(
    reasons: list[str],
    expected_explanations: list[str],
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:
    complete_lead(state, budget=Decimal("3000000"))
    prepare_context(nodes, state)
    context = state["response_context"]
    assert context is not None
    context.qualification.reasons = reasons

    content = nodes.generate_response(state)["messages"][0].content
    assert isinstance(content, str)
    assert "do not currently meet our initial qualification criteria." in content
    assert "we can reassess your qualification." in content
    for explanation in expected_explanations:
        assert explanation in content
    assert "unknown_reason" not in content
    assert "  " not in content


def test_generate_response_missing_context(
    nodes: LeadQualificationNodes,
    state: AgentState,
    responder: Mock,
) -> None:

    state["response_context"] = None

    with pytest.raises(
        ValueError,
        match="Response context is missing",
    ):
        nodes.generate_response(state)

    responder.generate.assert_not_called()


def test_generate_response_missing_responder(
    extractor: Mock,
    nodes: LeadQualificationNodes,
    state: AgentState,
) -> None:

    prepare_context(nodes, state)

    unconfigured_nodes = LeadQualificationNodes(
        extractor=extractor,
    )

    with pytest.raises(
        ValueError,
        match="Lead responder is not configured",
    ):
        unconfigured_nodes.generate_response(state)


def test_generate_response_propagates_unexpected_error(
    nodes: LeadQualificationNodes,
    state: AgentState,
    responder: Mock,
) -> None:

    prepare_context(nodes, state)

    responder.generate.side_effect = TypeError("Unexpected programming error")

    with pytest.raises(
        TypeError,
        match="Unexpected programming error",
    ):
        nodes.generate_response(state)
