from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.nodes import LeadQualificationNodes
from app.agents.lead_qualification.state import create_initial_state
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource
from app.domain.leads.rules import (
    QualificationRules,
    qualify_lead,
)


extractor = Mock(spec=LeadExtractor)

nodes = LeadQualificationNodes(extractor=extractor)


lead = Lead(
    business_id=uuid4(),
    customer_id=uuid4(),
    source=LeadSource.WEBSITE,
    requirement="3 BHK apartment",
    budget=Decimal("8500000"),
    currency="INR",
    location="Whitefield",
)


rules = QualificationRules(
    minimum_budget=Decimal("5000000"),
    currency="INR",
    supported_locations=["Whitefield", "Sarjapur"],
    maximum_timeline_days=90,
)


state = create_initial_state(lead, rules)


state["messages"] = [
    HumanMessage(
        content="I want a 3 BHK apartment."
    ),
    AIMessage(
        content="What is your preferred location and budget?"
    ),
    HumanMessage(
        content="Whitefield. My budget is ₹85 lakhs."
    ),
]


state["qualification_result"] = qualify_lead(
    lead=lead,
    rules=rules,
)


output = nodes.prepare_response_context(state)


print("\nNODE OUTPUT:")
print(output)


print("\nRESPONSE CONTEXT:")
print(
    output["response_context"].model_dump_json(indent=4)
)


assert output["response_context"].fields_to_ask == [
    "timeline_days"
]

assert len(
    output["response_context"].conversation_history
) == 2

assert state["response_context"] is None

extractor.extract.assert_not_called()

print("\nALL ASSERTIONS PASSED")