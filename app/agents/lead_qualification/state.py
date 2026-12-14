from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from app.agents.lead_qualification.schemas import LeadExtraction
from app.domain.leads.entities import Lead
from app.domain.leads.rules import QualificationResult, QualificationRules
from app.agents.lead_qualification.schemas import (
    LeadExtraction,
    ResponseContext,
)


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    lead: Lead
    rules: QualificationRules
    qualification_result: QualificationResult | None
    extracted_information: LeadExtraction | None
    response_context: ResponseContext | None


def create_initial_state(lead: Lead, rules: QualificationRules) -> AgentState:
    return {
        "messages": [],
        "lead": lead,
        "rules": rules,
        "qualification_result": None,
        "extracted_information": None,
        "response_context": None,
    }
