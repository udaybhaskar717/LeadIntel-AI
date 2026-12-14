from decimal import Decimal
from uuid import uuid4

from langchain_core.messages import HumanMessage

from app.agents.lead_qualification.extractor import (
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
)
from app.agents.lead_qualification.state import (
    create_initial_state,
)
from app.core.llm import create_chat_model
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource
from app.domain.leads.rules import QualificationRules


# Initialize dependencies

model = create_chat_model()

extractor = LeadExtractor(model=model)

responder = LeadResponder(model=model)

checkpointer = create_checkpointer()


# Build graph

graph = build_lead_qualification_graph(
    extractor=extractor,
    responder=responder,
    checkpointer=checkpointer,
)


# Initialize business data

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


# Initialize conversation

state = create_initial_state(
    lead=lead,
    rules=rules,
)

state["messages"] = [
    HumanMessage(
        content="My budget is ₹85 lakhs."
    )
]

config = {
    "configurable": {
        "thread_id": str(uuid4())
    }
}


from app.domain.leads.enums import QualificationStatus


conversation = [
    (
        "My budget is ₹85 lakhs.",
        QualificationStatus.PENDING,
        ["requirement", "location"],
    ),
    (
        "I want a 3 BHK apartment in Whitefield.",
        QualificationStatus.PENDING,
        ["timeline_days"],
    ),
    (
        "I am planning to purchase within two months.",
        QualificationStatus.QUALIFIED,
        [],
    ),
    (
        "Actually, my budget has reduced to ₹30 lakhs.",
        QualificationStatus.UNQUALIFIED,
        [],
    ),
    (
        "I can increase my budget to ₹70 lakhs.",
        QualificationStatus.QUALIFIED,
        [],
    ),
]


total_input_tokens = 0
total_output_tokens = 0


for turn, (
    customer_message,
    expected_status,
    expected_fields,
) in enumerate(conversation, start=1):

    print("\n" + "=" * 70)
    print(f"CONVERSATION TURN: {turn}")
    print("=" * 70)

    print("\nCUSTOMER:")
    print(customer_message)

    if turn == 1:

        state["messages"] = [
            HumanMessage(content=customer_message)
        ]

        result = graph.invoke(
            state,
            config=config,
        )

    else:

        result = graph.invoke(
            {
                "messages": [
                    HumanMessage(
                        content=customer_message
                    )
                ]
            },
            config=config,
        )

    response = result["messages"][-1]

    qualification = result["qualification_result"]

    context = result["response_context"]

    current_lead = result["lead"]

    print("\nASSISTANT:")
    print(response.content)

    print("\nLEAD INFORMATION:")
    print(
        context.lead_information.model_dump_json(
            indent=4
        )
    )

    print("\nQUALIFICATION:")
    print(qualification.model_dump_json(indent=4))

    print("\nFIELDS TO ASK:")
    print(context.fields_to_ask)

    print("\nCONVERSATION HISTORY SIZE:")
    print(len(result["messages"]))

    print("\nRESPONSE TOKEN USAGE:")

    usage = response.usage_metadata

    print(usage)

    if usage is not None:

        total_input_tokens += usage["input_tokens"]

        total_output_tokens += usage["output_tokens"]

    # Verify deterministic business behaviour

    assert qualification.status == expected_status

    assert context.fields_to_ask == expected_fields

    assert current_lead.id == lead.id

    assert len(result["messages"]) == turn * 2

    assert len(context.conversation_history) == (
        turn - 1
    ) * 2

    assert context.current_message == customer_message

    print("\nALL TURN ASSERTIONS PASSED")


print("\n" + "=" * 70)
print("FINAL CONVERSATION SUMMARY")
print("=" * 70)


print("\nFINAL LEAD:")
print(result["lead"])


print("\nCOMPLETE CONVERSATION:")

for message in result["messages"]:

    print(
        f"{message.type.upper()}: "
        f"{message.content}"
    )


print("\nTOTAL RESPONSE GENERATION TOKENS:")

print(
    {
        "input_tokens": total_input_tokens,
        "output_tokens": total_output_tokens,
        "total_tokens": (
            total_input_tokens
            + total_output_tokens
        ),
    }
)


print("\nALL CONVERSATION ASSERTIONS PASSED")


from app.agents.lead_qualification.schemas import (
    ResponseContext,
)


snapshot = graph.get_state(config)

restored_context = snapshot.values["response_context"]

restored_lead = snapshot.values["lead"]

restored_messages = snapshot.values["messages"]


assert isinstance(
    restored_context,
    ResponseContext,
)

assert restored_lead.id == lead.id

assert restored_lead.budget == Decimal("7000000")

assert restored_lead.requirement == "3 BHK apartment"

assert restored_lead.location == "Whitefield"

assert restored_lead.timeline_days == 60

assert len(restored_messages) == 10

assert (
    snapshot.values["qualification_result"].status
    == QualificationStatus.QUALIFIED
)


print("\nCHECKPOINT RESTORATION SUCCESSFUL")