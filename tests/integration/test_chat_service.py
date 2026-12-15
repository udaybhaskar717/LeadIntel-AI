from decimal import Decimal
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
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
from app.domain.leads.enums import (
    LeadSource,
    QualificationStatus,
)
from app.domain.leads.rules import QualificationRules
from app.schemas.chat import ChatRequest
from app.services.chat import ChatService
from app.services.exceptions import (
    ChatProcessingError,
    ConversationNotFoundError,
)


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
def service(
    extractor,
    responder,
    rules,
) -> ChatService:

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
        checkpointer=create_checkpointer(),
    )

    return ChatService(
        graph=graph,
        rules=rules,
        business_id=uuid4(),
    )


def get_conversation_state(
    service: ChatService,
    conversation_id: UUID,
):

    config = {
        "configurable": {
            "thread_id": str(conversation_id),
        }
    }

    return service.graph.get_state(config).values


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


def test_create_new_conversation(
    service,
    extractor,
):

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    response = service.chat(ChatRequest(message="My budget is ₹85 lakhs."))

    assert isinstance(
        response.conversation_id,
        UUID,
    )

    assert response.qualification_status == QualificationStatus.PENDING

    assert response.message.strip()

    state = get_conversation_state(
        service,
        response.conversation_id,
    )

    assert state["lead"].budget == Decimal("8500000")

    assert state["lead"].source == LeadSource.API

    assert state["lead"].business_id == service.business_id

    assert len(state["messages"]) == 2


def test_continue_existing_conversation(
    service,
    extractor,
):

    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            requirement="3 BHK apartment",
        ),
    ]

    first = service.chat(ChatRequest(message="My budget is ₹85 lakhs."))

    first_state = get_conversation_state(
        service,
        first.conversation_id,
    )

    second = service.chat(
        ChatRequest(
            conversation_id=first.conversation_id,
            message="I want a 3 BHK apartment.",
        )
    )

    second_state = get_conversation_state(
        service,
        second.conversation_id,
    )

    assert first.conversation_id == second.conversation_id

    assert first_state["lead"].id == second_state["lead"].id

    assert second_state["lead"].budget == Decimal("8500000")

    assert second_state["lead"].requirement == "3 BHK apartment"

    assert len(second_state["messages"]) == 4


def test_qualify_complete_lead(
    service,
    extractor,
    responder,
):

    extractor.extract.return_value = complete_extraction()

    response = service.chat(
        ChatRequest(
            message=("I want a 3 BHK in Whitefield for ₹85 lakhs within two months.")
        )
    )

    assert response.qualification_status == QualificationStatus.QUALIFIED

    assert "requirements meet" in response.message.lower()

    responder.generate.assert_not_called()


def test_budget_correction_changes_qualification(
    service,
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

    first = service.chat(ChatRequest(message="My complete requirements."))

    second = service.chat(
        ChatRequest(
            conversation_id=first.conversation_id,
            message="Reduce my budget to ₹30 lakhs.",
        )
    )

    third = service.chat(
        ChatRequest(
            conversation_id=first.conversation_id,
            message="Increase my budget to ₹70 lakhs.",
        )
    )

    assert first.qualification_status == QualificationStatus.QUALIFIED

    assert second.qualification_status == QualificationStatus.UNQUALIFIED

    assert third.qualification_status == QualificationStatus.QUALIFIED

    assert "below" in second.message.lower()

    assert "requirements meet" in third.message.lower()

    assert "below" not in third.message.lower()

    state = get_conversation_state(
        service,
        first.conversation_id,
    )

    assert state["lead"].budget == Decimal("7000000")

    assert state["lead"].location == "Whitefield"

    assert state["lead"].timeline_days == 60

    assert len(state["messages"]) == 6

    responder.generate.assert_not_called()


def test_conversation_isolation(
    service,
    extractor,
):

    extractor.extract.side_effect = [
        LeadExtraction(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        LeadExtraction(
            budget=Decimal("3000000"),
            currency="INR",
        ),
        LeadExtraction(location="Whitefield"),
        LeadExtraction(location="Sarjapur"),
    ]

    first = service.chat(ChatRequest(message="My budget is ₹85 lakhs."))

    second = service.chat(ChatRequest(message="My budget is ₹30 lakhs."))

    service.chat(
        ChatRequest(
            conversation_id=first.conversation_id,
            message="Whitefield",
        )
    )

    service.chat(
        ChatRequest(
            conversation_id=second.conversation_id,
            message="Sarjapur",
        )
    )

    state_a = get_conversation_state(
        service,
        first.conversation_id,
    )

    state_b = get_conversation_state(
        service,
        second.conversation_id,
    )

    assert first.conversation_id != second.conversation_id

    assert state_a["lead"].budget == Decimal("8500000")

    assert state_b["lead"].budget == Decimal("3000000")

    assert state_a["lead"].location == "Whitefield"

    assert state_b["lead"].location == "Sarjapur"

    assert len(state_a["messages"]) == 4

    assert len(state_b["messages"]) == 4


def test_unknown_conversation(
    service,
    extractor,
    responder,
):

    with pytest.raises(
        ConversationNotFoundError,
        match="Conversation not found",
    ):
        service.chat(
            ChatRequest(
                conversation_id=uuid4(),
                message="Hello",
            )
        )

    extractor.extract.assert_not_called()

    responder.generate.assert_not_called()


def test_extraction_failure(
    service,
    extractor,
    responder,
):

    extractor.extract.side_effect = ExtractionError("Internal extraction failure")

    with pytest.raises(
        ChatProcessingError,
        match="Customer message processing failed",
    ) as error:
        service.chat(ChatRequest(message="Hello"))

    assert isinstance(
        error.value.__cause__,
        ExtractionError,
    )

    responder.generate.assert_not_called()


def test_response_generation_failure(
    service,
    extractor,
    responder,
):

    extractor.extract.return_value = LeadExtraction(
        budget=Decimal("8500000"),
        currency="INR",
    )

    responder.generate.side_effect = ResponseGenerationError(
        "Response generation failed"
    )

    response = service.chat(ChatRequest(message="My budget is ₹85 lakhs."))

    assert response.qualification_status == QualificationStatus.PENDING

    assert response.message.strip()

    assert "property" in response.message.lower()

    assert "location" in response.message.lower()

    responder.generate.assert_called_once()

    state = get_conversation_state(
        service,
        response.conversation_id,
    )

    assert len(state["messages"]) == 2


def test_independent_conversation_entities(
    service,
    extractor,
):

    extractor.extract.return_value = LeadExtraction()

    first = service.chat(ChatRequest(message="Hello"))

    second = service.chat(ChatRequest(message="Hello"))

    lead_a = get_conversation_state(
        service,
        first.conversation_id,
    )["lead"]

    lead_b = get_conversation_state(
        service,
        second.conversation_id,
    )["lead"]

    assert first.conversation_id != second.conversation_id

    assert lead_a.id != lead_b.id

    assert lead_a.customer_id != lead_b.customer_id

    assert lead_a.business_id == lead_b.business_id == service.business_id


def test_response_contract(
    service,
    extractor,
):

    extractor.extract.return_value = complete_extraction()

    response = service.chat(ChatRequest(message="My property requirements."))

    payload = response.model_dump(mode="json")

    assert set(payload) == {
        "conversation_id",
        "message",
        "qualification_status",
        "lead_information",
        "missing_fields",
        "qualification_reasons",
    }

    assert payload["conversation_id"] == str(response.conversation_id)

    assert payload["qualification_status"] == "qualified"

    assert isinstance(payload["message"], str)

    assert payload["lead_information"] == {
        "requirement": "3 BHK apartment",
        "budget": "8500000",
        "currency": "INR",
        "location": "Whitefield",
        "timeline_days": 60,
    }
    assert payload["missing_fields"] == []
    assert payload["qualification_reasons"] == []
