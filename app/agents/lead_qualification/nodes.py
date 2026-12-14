from datetime import UTC, datetime

from langchain_core.messages import AIMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.schemas import LeadExtraction
from app.agents.lead_qualification.state import AgentState
from app.domain.leads.entities import Lead
from app.domain.leads.rules import (
    QualificationResult,
    qualify_lead,
)


class LeadQualificationNodes:
    def __init__(self, extractor: LeadExtractor) -> None:
        self.extractor = extractor

    def extract_information(self, state: AgentState) -> dict[str, LeadExtraction]:

        extracted_information = self.extractor.extract(state["messages"])

        return {"extracted_information": extracted_information}

    def update_lead(self, state: AgentState) -> dict[str, Lead]:
        lead = state["lead"]

        extracted_information = state["extracted_information"]

        if extracted_information is None:
            raise ValueError("Extracted information is missing.")

        updates = extracted_information.model_dump(exclude_none=True)

        if not updates:
            return {"lead": lead}

        lead_data = lead.model_dump()
        lead_data.update(updates)

        lead_data["updated_at"] = datetime.now(UTC)

        updated_lead = Lead.model_validate(lead_data)

        return {"lead": updated_lead}

    def evaluate_qualification(
        self, state: AgentState
    ) -> dict[str, QualificationResult]:
        lead = state["lead"]
        rules = state["rules"]

        qualification_result = qualify_lead(lead, rules)

        return {"qualification_result": qualification_result}

    def ask_missing_information(self, state: AgentState) -> dict[str, list[AIMessage]]:
        result = state["qualification_result"]

        if result is None:
            raise ValueError("Qualification result is missing.")

        question_mapping = {
            "requirement": "What type of property are you looking for?",
            "budget": "What is your budget for the property?",
            "location": "Which location are you interested in?",
            "currency": "What currency are you using for the budget?",
            "timeline_days": "When are you planning to purchase the property?",
        }
        questions = [
            question_mapping[field]
            for field in result.missing_fields
            if field in question_mapping
        ]
        response = "\n".join(questions)

        return {"messages": [AIMessage(content=response)]}

    def qualified_response(self, state: AgentState) -> dict[str, list[AIMessage]]:

        response = (
            "Thank you for sharing your requirements. "
            "Your requirements match our current "
            "qualification criteria."
        )

        return {"messages": [AIMessage(content=response)]}

    def unqualified_response(self, state: AgentState) -> dict[str, list[AIMessage]]:

        response = (
            "Thank you for sharing your requirements. "
            "Unfortunately, your current requirements "
            "do not match our qualification criteria."
        )

        return {"messages": [AIMessage(content=response)]}
