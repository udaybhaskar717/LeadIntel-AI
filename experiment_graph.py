from decimal import Decimal
from uuid import uuid4

from langchain_core.messages import HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.graph import (
    build_lead_qualification_graph,
)
from app.agents.lead_qualification.state import create_initial_state
from app.core.llm import create_chat_model
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource
from app.domain.leads.rules import QualificationRules

# Initialize dependencies

model = create_chat_model()

extractor = LeadExtractor(model)

graph = build_lead_qualification_graph(extractor)


# Initialize business entities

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


# Initialize state

state = create_initial_state(lead, rules)

state["messages"] = [HumanMessage(content="My budget is ₹85 lakhs.")]


# Execute workflow

result = graph.invoke(state)


# Display results

print("\nQUALIFICATION RESULT:")
print(result["qualification_result"])

print("\nCONVERSATION:")

for message in result["messages"]:
    print(f"{message.type}: {message.content}")
