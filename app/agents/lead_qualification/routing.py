from typing import Literal

from app.agents.lead_qualification.state import AgentState
from app.domain.leads.enums import QualificationStatus


def route_qualification(
    state: AgentState,
) -> Literal[
    "ask_missing_information",
    "qualified_response",
    "unqualified_response",
]:
    qualification_result = state.get("qualification_result")

    if qualification_result is None:
        raise ValueError("Qualification result is missing")

    if qualification_result.status == QualificationStatus.QUALIFIED:
        return "qualified_response"

    if qualification_result.status == QualificationStatus.PENDING:
        return "ask_missing_information"

    if qualification_result.status == QualificationStatus.UNQUALIFIED:
        return "unqualified_response"

    raise ValueError("Unknown qualification status")
