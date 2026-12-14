from decimal import Decimal

from app.agents.lead_qualification.schemas import (
    ConversationMessage,
    LeadInformation,
    QualificationContext,
    ResponseContext,
)
from app.domain.leads.enums import QualificationStatus

from app.core.llm import create_chat_model

from app.agents.lead_qualification.responder import (
    LeadResponder,
)


context = ResponseContext(
    conversation_history=[
        ConversationMessage(
            role="human",
            content="I want a 3 BHK apartment.",
        ),
        ConversationMessage(
            role="ai",
            content="What is your preferred location and budget?",
        ),
    ],
    current_message="Whitefield. My budget is ₹85 lakhs.",
    lead_information=LeadInformation(
        requirement="3 BHK apartment",
        budget=Decimal("8500000"),
        currency="INR",
        location="Whitefield",
    ),
    qualification=QualificationContext(
        status=QualificationStatus.PENDING,
        missing_fields=["timeline_days"],
    ),
    fields_to_ask=["timeline_days"],
)

print(type(context))

print(context.model_dump_json(indent=4))


model = create_chat_model()

responder = LeadResponder(model=model)

response = responder.generate(context)


print("\nRESPONSE TYPE:")
print(type(response))


print("\nCOMPLETE AI MESSAGE:")
print(response)


print("\nCUSTOMER RESPONSE:")
print(response.content)


print("\nTOKEN USAGE:")
print(response.usage_metadata)


print("\nRESPONSE METADATA:")
print(response.response_metadata)