from decimal import Decimal
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.agents.lead_qualification.extractor import (
    ExtractionError,
    LeadExtractor,
)
from app.agents.lead_qualification.graph import (
    build_lead_qualification_graph,
)
from app.agents.lead_qualification.memory import (
    create_checkpointer,
)
from app.agents.lead_qualification.responder import (
    LeadResponder,
    ResponseGenerationError,
)
from app.agents.lead_qualification.schemas import (
    LeadExtraction,
)
from app.core.config import Settings
from app.main import create_app

CHAT_URL = "/api/v1/chat"


@pytest.fixture
def extractor() -> Mock:
    return Mock(spec=LeadExtractor)


@pytest.fixture
def responder() -> Mock:

    mock = Mock(spec=LeadResponder)

    mock.generate.side_effect = lambda context: AIMessage(
        content="Could you share more information?"
    )

    return mock


@pytest.fixture
def graph(extractor, responder):

    return build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
        checkpointer=create_checkpointer(),
    )


@pytest.fixture
def client(monkeypatch, graph):

    monkeypatch.setattr(
        "app.main.settings",
        Settings(
            _env_file=None,
            environment="testing",
            debug=False,
            api_v1_prefix="/api/v1",
            minimum_budget=Decimal("5000000"),
            business_currency="INR",
            supported_locations=["Whitefield", "Sarjapur"],
            maximum_timeline_days=90,
        ),
    )
    monkeypatch.setattr(
        "app.main.create_agent_runtime",
        lambda: graph,
    )

    application = create_app()

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client


def complete_extraction(
    budget: str = "8500000",
) -> LeadExtraction:

    return LeadExtraction(
        requirement="3 BHK apartment",
        budget=Decimal(budget),
        currency="INR",
        location="Whitefield",
        timeline_days=60,
    )


def test_create_conversation(client, extractor):

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    response = client.post(
        CHAT_URL,
        json={
            "message": "My budget is ₹85 lakhs.",
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert UUID(payload["conversation_id"])

    assert payload["qualification_status"] == "pending"

    assert payload["message"].strip()

    assert set(payload) == {
        "conversation_id",
        "message",
        "qualification_status",
        "lead_information",
        "missing_fields",
        "qualification_reasons",
    }
    assert payload["lead_information"] == {
        "requirement": None,
        "budget": "8500000",
        "currency": "INR",
        "location": None,
        "timeline_days": None,
    }
    assert payload["missing_fields"] == ["requirement", "location", "timeline_days"]
    assert payload["qualification_reasons"] == []


def test_multi_turn_conversation(
    client,
    extractor,
    responder,
):

    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
            location="Whitefield",
        ),
        LeadExtraction(timeline_days=60),
    ]

    first = client.post(
        CHAT_URL,
        json={"message": "My budget is ₹85 lakhs."},
    )

    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        CHAT_URL,
        json={
            "conversation_id": conversation_id,
            "message": "I want a 3 BHK in Whitefield.",
        },
    )

    third = client.post(
        CHAT_URL,
        json={
            "conversation_id": conversation_id,
            "message": "Within two months.",
        },
    )

    assert second.status_code == 200
    assert third.status_code == 200

    assert second.json()["conversation_id"] == conversation_id

    assert third.json()["conversation_id"] == conversation_id

    assert second.json()["qualification_status"] == "pending"

    assert third.json()["qualification_status"] == "qualified"

    assert second.json()["lead_information"] == {
        "requirement": "3 BHK apartment",
        "budget": "8500000",
        "currency": "INR",
        "location": "Whitefield",
        "timeline_days": None,
    }
    assert second.json()["missing_fields"] == ["timeline_days"]
    assert third.json()["lead_information"] == {
        **second.json()["lead_information"],
        "timeline_days": 60,
    }
    assert third.json()["missing_fields"] == []
    assert third.json()["qualification_reasons"] == []

    assert responder.generate.call_count == 2


def test_budget_correction(
    client,
    extractor,
    responder,
):

    extractor.extract.side_effect = [
        complete_extraction("8500000"),
        LeadExtraction(
            budget=Decimal("3000000"),
            currency="INR",
        ),
        LeadExtraction(
            budget=Decimal("7000000"),
            currency="INR",
        ),
    ]

    first = client.post(
        CHAT_URL,
        json={"message": "My complete requirements."},
    )

    assert first.status_code == 200

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        CHAT_URL,
        json={
            "conversation_id": conversation_id,
            "message": "Reduce my budget to ₹30 lakhs.",
        },
    )

    third = client.post(
        CHAT_URL,
        json={
            "conversation_id": conversation_id,
            "message": "Increase my budget to ₹70 lakhs.",
        },
    )

    assert second.status_code == 200
    assert third.status_code == 200

    assert first.json()["qualification_status"] == "qualified"

    assert second.json()["qualification_status"] == "unqualified"

    assert third.json()["qualification_status"] == "qualified"

    assert first.json()["lead_information"]["budget"] == "8500000"
    assert second.json()["lead_information"]["budget"] == "3000000"
    assert third.json()["lead_information"]["budget"] == "7000000"
    assert second.json()["lead_information"]["location"] == "Whitefield"
    assert second.json()["missing_fields"] == []
    assert second.json()["qualification_reasons"] == ["budget_below_minimum"]
    assert third.json()["qualification_reasons"] == []

    assert "below" in second.json()["message"].lower()

    assert "requirements meet" in (third.json()["message"].lower())

    assert "below" not in third.json()["message"].lower()

    responder.generate.assert_not_called()


def test_unknown_conversation(
    client,
    extractor,
    responder,
):

    response = client.post(
        CHAT_URL,
        json={
            "conversation_id": str(uuid4()),
            "message": "Hello",
        },
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Conversation not found",
    }

    extractor.extract.assert_not_called()

    responder.generate.assert_not_called()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": ""},
        {"message": "     "},
        {"message": None},
        {"message": 123},
        {"message": "x" * 4001},
        {
            "conversation_id": "invalid-uuid",
            "message": "Hello",
        },
        {
            "message": "Hello",
            "qualification_status": "qualified",
        },
        {
            "message": ["Hello"],
        },
    ],
)
def test_invalid_request(
    client,
    extractor,
    responder,
    payload,
):

    response = client.post(
        CHAT_URL,
        json=payload,
    )

    assert response.status_code == 422

    assert "detail" in response.json()

    extractor.extract.assert_not_called()

    responder.generate.assert_not_called()


def test_malformed_json(client, extractor):

    response = client.post(
        CHAT_URL,
        content='{"message":',
        headers={
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 422

    extractor.extract.assert_not_called()


def test_extraction_failure(
    client,
    extractor,
    responder,
):

    extractor.extract.side_effect = ExtractionError("Sensitive internal provider error")

    response = client.post(
        CHAT_URL,
        json={"message": "Hello"},
    )

    assert response.status_code == 502

    assert response.json() == {
        "detail": "Customer message processing failed",
    }

    assert "Sensitive internal" not in response.text

    responder.generate.assert_not_called()


def test_response_generation_failure(
    client,
    extractor,
    responder,
):

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    responder.generate.side_effect = ResponseGenerationError("Provider unavailable")

    response = client.post(
        CHAT_URL,
        json={"message": "My budget is ₹85 lakhs."},
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["qualification_status"] == "pending"

    assert "property" in payload["message"].lower()

    assert "location" in payload["message"].lower()

    responder.generate.assert_called_once()


def test_unexpected_internal_error(
    client,
    extractor,
):

    extractor.extract.side_effect = RuntimeError(
        "Sensitive internal application failure"
    )

    response = client.post(
        CHAT_URL,
        json={"message": "Hello"},
    )

    assert response.status_code == 500

    assert "Sensitive internal" not in response.text


def test_conversation_isolation(
    client,
    extractor,
    graph,
):

    extractor.extract.side_effect = [
        complete_extraction("8500000"),
        LeadExtraction(
            requirement="2 BHK apartment",
            budget=Decimal("4000000"),
            currency="INR",
            location="Sarjapur",
            timeline_days=30,
        ),
        LeadExtraction(),
    ]

    first = client.post(
        CHAT_URL,
        json={"message": "Customer A requirements"},
    )

    second = client.post(
        CHAT_URL,
        json={"message": "Customer B requirements"},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    id_a = first.json()["conversation_id"]
    id_b = second.json()["conversation_id"]

    assert id_a != id_b

    third = client.post(
        CHAT_URL,
        json={
            "conversation_id": id_a,
            "message": "My requirements remain unchanged.",
        },
    )

    assert third.status_code == 200

    assert first.json()["qualification_status"] == "qualified"

    assert second.json()["qualification_status"] == "unqualified"

    assert third.json()["qualification_status"] == "qualified"

    state_a = graph.get_state({"configurable": {"thread_id": id_a}}).values

    state_b = graph.get_state({"configurable": {"thread_id": id_b}}).values

    assert state_a["lead"].budget == Decimal("8500000")

    assert state_b["lead"].budget == Decimal("4000000")

    assert state_a["lead"].location == "Whitefield"

    assert state_b["lead"].location == "Sarjapur"

    assert len(state_a["messages"]) == 4

    assert len(state_b["messages"]) == 2


def test_shared_application_runtime(
    client,
    extractor,
):

    extractor.extract.return_value = LeadExtraction()

    service_before = client.app.state.chat_service

    graph_before = client.app.state.agent_graph

    for _ in range(3):
        response = client.post(
            CHAT_URL,
            json={"message": "Hello"},
        )

        assert response.status_code == 200

    assert client.app.state.chat_service is service_before

    assert client.app.state.agent_graph is graph_before

    assert service_before.graph is graph_before


def test_chat_endpoint_registered(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert CHAT_URL in schema["paths"]

    assert "post" in schema["paths"][CHAT_URL]

    operation = schema["paths"][CHAT_URL]["post"]

    assert "200" in operation["responses"]

    assert "404" in operation["responses"]

    assert "422" in operation["responses"]

    assert "502" in operation["responses"]
