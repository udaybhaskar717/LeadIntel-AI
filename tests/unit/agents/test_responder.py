import json
from decimal import Decimal
from unittest.mock import Mock

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
)

from app.agents.lead_qualification.prompts import (
    RESPONSE_GENERATION_SYSTEM_PROMPT,
)
from app.agents.lead_qualification.responder import (
    LeadResponder,
    ResponseGenerationError,
)
from app.agents.lead_qualification.schemas import (
    LeadInformation,
    QualificationContext,
    ResponseContext,
)
from app.domain.leads.enums import QualificationStatus


@pytest.fixture
def model() -> Mock:
    return Mock(spec=BaseChatModel)


@pytest.fixture
def responder(model: Mock) -> LeadResponder:
    return LeadResponder(model=model)


@pytest.fixture
def context() -> ResponseContext:

    return ResponseContext(
        conversation_history=[],
        current_message="My budget is ₹85 lakhs.",
        lead_information=LeadInformation(
            budget=Decimal("8500000"),
            currency="INR",
        ),
        qualification=QualificationContext(
            status=QualificationStatus.PENDING,
            missing_fields=[
                "requirement",
                "location",
                "timeline_days",
            ],
        ),
        fields_to_ask=[
            "requirement",
            "location",
        ],
    )

def test_generate_valid_response(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    expected_response = AIMessage(
        content=(
            "What type of property are you looking "
            "for, and which location do you prefer?"
        )
    )

    model.invoke.return_value = expected_response

    response = responder.generate(context)

    assert response is expected_response

    model.invoke.assert_called_once()

def test_generate_constructs_prompt(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content="What property are you looking for?"
    )

    responder.generate(context)

    messages = model.invoke.call_args.args[0]

    assert len(messages) == 2

    assert isinstance(messages[0], SystemMessage)

    assert isinstance(messages[1], HumanMessage)

    assert (
        messages[0].content
        == RESPONSE_GENERATION_SYSTEM_PROMPT
    )

def test_generate_serializes_context(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content="Which location do you prefer?"
    )

    responder.generate(context)

    messages = model.invoke.call_args.args[0]

    payload = json.loads(messages[1].content)

    assert payload == context.model_dump(mode="json")

    assert (
        payload["lead_information"]["budget"]
        == "8500000"
    )

    assert payload["qualification"]["status"] == "pending"

    assert payload["fields_to_ask"] == [
        "requirement",
        "location",
    ]

def test_generate_handles_model_failure(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    original_error = TimeoutError(
        "Model request timed out"
    )

    model.invoke.side_effect = original_error

    with pytest.raises(
        ResponseGenerationError,
        match="Customer response generation failed",
    ) as exc_info:

        responder.generate(context)

    assert exc_info.value.__cause__ is original_error

@pytest.mark.parametrize(
    "content",
    [
        "",
        "   \n\t",
    ],
)
def test_generate_rejects_empty_response(
    content: str,
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content=content
    )

    with pytest.raises(
        ResponseGenerationError,
        match="Generated response is empty",
    ):

        responder.generate(context)

def test_generate_rejects_invalid_message_type(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = HumanMessage(
        content="Unexpected human message"
    )

    with pytest.raises(
        ResponseGenerationError,
        match="Unexpected response message type",
    ):

        responder.generate(context)

def test_generate_rejects_non_text_response(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content=[
            {
                "type": "text",
                "text": "What is your requirement?",
            }
        ]
    )

    with pytest.raises(
        ResponseGenerationError,
        match="Expected a text response",
    ):

        responder.generate(context)


def test_generate_rejects_tool_calls(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content="Searching properties.",
        tool_calls=[
            {
                "name": "search_properties",
                "args": {
                    "location": "Whitefield",
                },
                "id": "call_001",
                "type": "tool_call",
            }
        ],
    )

    with pytest.raises(
        ResponseGenerationError,
        match="Unexpected tool calls",
    ):

        responder.generate(context)

def test_generate_rejects_invalid_tool_calls(
    model: Mock,
    responder: LeadResponder,
    context: ResponseContext,
) -> None:

    model.invoke.return_value = AIMessage(
        content="Searching properties.",
        invalid_tool_calls=[
            {
                "name": "search_properties",
                "args": "{invalid_json",
                "id": "call_002",
                "error": "Invalid JSON",
                "type": "invalid_tool_call",
            }
        ],
    )

    with pytest.raises(
        ResponseGenerationError,
        match="Unexpected tool calls",
    ):

        responder.generate(context)



