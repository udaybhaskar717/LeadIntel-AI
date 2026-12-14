from decimal import Decimal
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agents.lead_qualification.state import (
    AgentState,
    create_initial_state,
)
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource
from app.domain.leads.rules import QualificationRules


@pytest.fixture
def lead() -> Lead:
    return Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
    )


@pytest.fixture
def rules() -> QualificationRules:
    return QualificationRules(
        minimum_budget=Decimal("5000000"),
        currency="INR",
        supported_locations=["Whitefield", "Sarjapur"],
        maximum_timeline_days=90,
    )


def test_initial_state(
    lead: Lead,
    rules: QualificationRules,
) -> None:

    state = create_initial_state(lead, rules)

    assert set(state.keys()) == {
        "messages",
        "lead",
        "rules",
        "qualification_result",
        "extracted_information",
        "response_context",
    }

    assert state["lead"] == lead
    assert state["rules"] == rules
    assert state["extracted_information"] is None
    assert state["response_context"] is None


def test_initial_messages_are_empty(
    lead: Lead,
    rules: QualificationRules,
) -> None:

    state = create_initial_state(lead, rules)

    assert state["messages"] == []


def test_initial_qualification_result(
    lead: Lead,
    rules: QualificationRules,
) -> None:

    state = create_initial_state(lead, rules)

    assert state["qualification_result"] is None


def test_message_accumulation() -> None:

    existing = [HumanMessage(content="I want a 3 BHK apartment.")]

    incoming = [AIMessage(content="What is your budget?")]

    result = add_messages(existing, incoming)

    assert len(result) == 2
    assert result[0].content == "I want a 3 BHK apartment."
    assert result[1].content == "What is your budget?"


def test_message_replacement() -> None:

    existing = [
        HumanMessage(
            content="My budget is 50 lakhs.",
            id="message-1",
        )
    ]

    incoming = [
        HumanMessage(
            content="My budget is 85 lakhs.",
            id="message-1",
        )
    ]

    result = add_messages(existing, incoming)

    assert len(result) == 1
    assert result[0].content == "My budget is 85 lakhs."


def test_independent_message_lists(
    lead: Lead,
    rules: QualificationRules,
) -> None:

    state_one = create_initial_state(lead, rules)
    state_two = create_initial_state(lead, rules)

    state_one["messages"].append(HumanMessage(content="Hello"))

    assert len(state_one["messages"]) == 1
    assert state_two["messages"] == []


def test_graph_message_reducer(
    lead: Lead,
    rules: QualificationRules,
) -> None:

    def respond(state: AgentState) -> dict[str, list[AIMessage]]:
        return {"messages": [AIMessage(content="What is your budget?")]}

    builder = StateGraph(AgentState)

    builder.add_node("respond", respond)

    builder.add_edge(START, "respond")
    builder.add_edge("respond", END)

    graph = builder.compile()

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="I want a 3 BHK apartment.")]

    result = graph.invoke(state)

    assert len(result["messages"]) == 2
    assert result["messages"][0].content == ("I want a 3 BHK apartment.")
    assert result["messages"][1].content == ("What is your budget?")
