from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.graph import (
    build_lead_qualification_graph,
)
from app.agents.lead_qualification.memory import (
    create_checkpointer,
)
from app.agents.lead_qualification.schemas import LeadExtraction
from app.agents.lead_qualification.state import (
    create_initial_state,
)
from app.domain.leads.entities import Lead
from app.domain.leads.enums import (
    LeadSource,
    QualificationStatus,
)
from app.domain.leads.rules import (
    QualificationResult,
    QualificationRules,
)


@pytest.fixture
def extractor():
    return Mock(spec=LeadExtractor)


@pytest.fixture
def graph(extractor):
    return build_lead_qualification_graph(
        extractor=extractor,
        checkpointer=create_checkpointer(),
    )


@pytest.fixture
def lead():
    return Lead(
        business_id=uuid4(),
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
    )


@pytest.fixture
def rules():
    return QualificationRules(
        minimum_budget=Decimal("5000000"),
        currency="INR",
        supported_locations=["Whitefield", "Sarjapur"],
        maximum_timeline_days=90,
    )


@pytest.fixture
def config():
    return {"configurable": {"thread_id": str(uuid4())}}


def test_information_retention(graph, extractor, lead, rules, config):
    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
        ),
        LeadExtraction(
            location="Whitefield",
            timeline_days=60,
        ),
    ]

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    result = graph.invoke(state, config=config)

    assert result["lead"].budget == Decimal("8500000")
    assert result["lead"].requirement is None

    result = graph.invoke(
        {"messages": [HumanMessage(content="I want a 3 BHK apartment.")]},
        config=config,
    )

    assert result["lead"].budget == Decimal("8500000")
    assert result["lead"].requirement == "3 BHK apartment"

    result = graph.invoke(
        {"messages": [HumanMessage(content="Whitefield, within two months.")]},
        config=config,
    )

    assert result["lead"].budget == Decimal("8500000")
    assert result["lead"].requirement == "3 BHK apartment"
    assert result["lead"].location == "Whitefield"
    assert result["lead"].timeline_days == 60
    assert result["lead"].currency == "INR"
    assert result["lead"].id == lead.id

    assert extractor.extract.call_count == 3


def test_conversation_history(graph, extractor, lead, rules, config):
    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
        ),
    ]

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    graph.invoke(state, config=config)

    result = graph.invoke(
        {"messages": [HumanMessage(content="I want a 3 BHK apartment.")]},
        config=config,
    )

    messages = result["messages"]

    assert len(messages) == 4

    assert isinstance(messages[0], HumanMessage)
    assert isinstance(messages[1], AIMessage)
    assert isinstance(messages[2], HumanMessage)
    assert isinstance(messages[3], AIMessage)

    assert messages[0].content == "My budget is ₹85 lakhs."
    assert messages[2].content == "I want a 3 BHK apartment."

    snapshot = graph.get_state(config)

    assert snapshot.values["messages"] == messages

    # Verify the extractor receives previous conversation history.
    extractor_messages = extractor.extract.call_args.args[0]

    assert len(extractor_messages) == 3
    assert extractor_messages[0].content == messages[0].content
    assert extractor_messages[1].content == messages[1].content
    assert extractor_messages[2].content == messages[2].content


def test_pending_to_qualified(graph, extractor, lead, rules, config):
    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
            location="Whitefield",
            timeline_days=60,
        ),
    ]

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    result = graph.invoke(state, config=config)

    assert result["qualification_result"].status == QualificationStatus.PENDING

    assert set(result["qualification_result"].missing_fields) == {
        "requirement",
        "location",
        "timeline_days",
    }

    result = graph.invoke(
        {
            "messages": [
                HumanMessage(
                    content=(
                        "I want a 3 BHK apartment in Whitefield within two months."
                    )
                )
            ]
        },
        config=config,
    )

    assert result["qualification_result"].status == QualificationStatus.QUALIFIED

    assert result["qualification_result"].missing_fields == []
    assert result["qualification_result"].reasons == []


def test_customer_corrections(graph, extractor, lead, rules, config):
    extractor.extract.side_effect = [
        LeadExtraction(
            requirement="3 BHK apartment",
            budget=Decimal("8500000"),
            currency="INR",
            location="Whitefield",
            timeline_days=60,
        ),
        LeadExtraction(
            budget=Decimal("3000000"),
        ),
        LeadExtraction(
            budget=Decimal("7000000"),
        ),
    ]

    state = create_initial_state(lead, rules)

    state["messages"] = [
        HumanMessage(
            content=(
                "I want a 3 BHK apartment in Whitefield "
                "within two months. My budget is ₹85 lakhs."
            )
        )
    ]

    # Initially qualified
    result = graph.invoke(state, config=config)

    assert result["qualification_result"].status == QualificationStatus.QUALIFIED

    # Customer reduces budget
    result = graph.invoke(
        {"messages": [HumanMessage(content="Actually, my budget is ₹30 lakhs.")]},
        config=config,
    )

    assert result["lead"].budget == Decimal("3000000")

    assert result["qualification_result"].status == QualificationStatus.UNQUALIFIED

    assert result["qualification_result"].reasons == ["budget_below_minimum"]

    # Customer increases budget
    result = graph.invoke(
        {"messages": [HumanMessage(content="I can increase it to ₹70 lakhs.")]},
        config=config,
    )

    assert result["lead"].budget == Decimal("7000000")

    assert result["qualification_result"].status == QualificationStatus.QUALIFIED

    assert result["qualification_result"].reasons == []

    # Previously collected information remains intact
    assert result["lead"].requirement == "3 BHK apartment"
    assert result["lead"].location == "Whitefield"
    assert result["lead"].timeline_days == 60
    assert result["lead"].currency == "INR"
    assert result["lead"].id == lead.id

    assert len(result["messages"]) == 6


def test_conversation_isolation(graph, extractor, lead, rules):
    lead_a = lead

    lead_b = Lead(
        business_id=lead_a.business_id,
        customer_id=uuid4(),
        source=LeadSource.WEBSITE,
    )

    config_a = {"configurable": {"thread_id": "thread_A"}}

    config_b = {"configurable": {"thread_id": "thread_B"}}

    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            budget=Decimal("3000000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
            location="Whitefield",
            timeline_days=60,
        ),
        LeadExtraction(
            requirement="2 BHK apartment",
            location="Sarjapur",
            timeline_days=30,
        ),
    ]

    state_a = create_initial_state(lead_a, rules)
    state_b = create_initial_state(lead_b, rules)

    state_a["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    state_b["messages"] = [HumanMessage(content="My budget is ₹30 lakhs.")]

    # Interleaved execution
    graph.invoke(state_a, config=config_a)
    graph.invoke(state_b, config=config_b)

    graph.invoke(
        {
            "messages": [
                HumanMessage(content=("3 BHK in Whitefield within two months."))
            ]
        },
        config=config_a,
    )

    graph.invoke(
        {"messages": [HumanMessage(content=("2 BHK in Sarjapur within one month."))]},
        config=config_b,
    )

    saved_a = graph.get_state(config_a).values
    saved_b = graph.get_state(config_b).values

    # Verify independent identities
    assert saved_a["lead"].id == lead_a.id
    assert saved_b["lead"].id == lead_b.id

    assert saved_a["lead"].id != saved_b["lead"].id

    # Verify independent information
    assert saved_a["lead"].budget == Decimal("8500000")
    assert saved_b["lead"].budget == Decimal("3000000")

    assert saved_a["lead"].location == "Whitefield"
    assert saved_b["lead"].location == "Sarjapur"

    # Verify independent qualification
    assert saved_a["qualification_result"].status == QualificationStatus.QUALIFIED

    assert saved_b["qualification_result"].status == QualificationStatus.UNQUALIFIED

    # Verify independent conversation history
    assert len(saved_a["messages"]) == 4
    assert len(saved_b["messages"]) == 4

    assert saved_a["messages"][0].content == "My budget is ₹85 lakhs."

    assert saved_b["messages"][0].content == "My budget is ₹30 lakhs."

    assert saved_a["messages"][2].content == "3 BHK in Whitefield within two months."

    assert saved_b["messages"][2].content == "2 BHK in Sarjapur within one month."

    assert extractor.extract.call_count == 4


def test_checkpoint_history(graph, extractor, lead, rules, config):
    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            budget=Decimal("7000000"),
        ),
    ]

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    graph.invoke(state, config=config)

    first_snapshot = graph.get_state(config)

    graph.invoke(
        {"messages": [HumanMessage(content="Change my budget to ₹70 lakhs.")]},
        config=config,
    )

    latest_snapshot = graph.get_state(config)

    historical_snapshot = graph.get_state(first_snapshot.config)

    assert historical_snapshot.values["lead"].budget == Decimal("8500000")

    assert latest_snapshot.values["lead"].budget == Decimal("7000000")

    assert len(historical_snapshot.values["messages"]) == 2
    assert len(latest_snapshot.values["messages"]) == 4

    history = list(graph.get_state_history(config))

    checkpoint_ids = [
        checkpoint.config["configurable"]["checkpoint_id"] for checkpoint in history
    ]

    assert len(checkpoint_ids) > 2

    assert len(checkpoint_ids) == len(set(checkpoint_ids))

    assert first_snapshot.config["configurable"]["checkpoint_id"] in checkpoint_ids

    assert latest_snapshot.next == ()


def test_checkpoint_deserialization(graph, extractor, lead, rules, config):
    extractor.extract.return_value = LeadExtraction(
        requirement="3 BHK apartment",
        budget=Decimal("8500000"),
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )

    state = create_initial_state(lead, rules)

    state["messages"] = [
        HumanMessage(content=("3 BHK in Whitefield, ₹85 lakhs, within two months."))
    ]

    result = graph.invoke(state, config=config)

    restored = graph.get_state(config).values

    # Verify reconstructed object types
    assert isinstance(restored["lead"], Lead)

    assert isinstance(
        restored["rules"],
        QualificationRules,
    )

    assert isinstance(
        restored["qualification_result"],
        QualificationResult,
    )

    assert isinstance(
        restored["extracted_information"],
        LeadExtraction,
    )

    assert isinstance(
        restored["lead"].budget,
        Decimal,
    )

    assert isinstance(
        restored["lead"].source,
        LeadSource,
    )

    assert isinstance(
        restored["qualification_result"].status,
        QualificationStatus,
    )

    # Verify reconstructed values
    assert restored["lead"] == result["lead"]
    assert restored["rules"] == rules

    assert restored["qualification_result"] == result["qualification_result"]

    assert restored["extracted_information"] == result["extracted_information"]

    assert restored["messages"] == result["messages"]


def test_checkpointer_lifecycle(extractor, lead, rules, config):
    checkpointer = create_checkpointer()

    graph_a = build_lead_qualification_graph(
        extractor=extractor,
        checkpointer=checkpointer,
    )

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    state = create_initial_state(lead, rules)

    state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]

    graph_a.invoke(state, config=config)

    # New graph, same checkpointer
    graph_b = build_lead_qualification_graph(
        extractor=extractor,
        checkpointer=checkpointer,
    )

    restored = graph_b.get_state(config).values

    assert restored["lead"].budget == Decimal("8500000")
    assert len(restored["messages"]) == 2

    # New graph, new checkpointer
    graph_c = build_lead_qualification_graph(
        extractor=extractor,
        checkpointer=create_checkpointer(),
    )

    empty_snapshot = graph_c.get_state(config)

    assert empty_snapshot.values == {}
