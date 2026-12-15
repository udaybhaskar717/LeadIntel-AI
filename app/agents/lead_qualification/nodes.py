from datetime import UTC, datetime

import structlog
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.responder import (
    LeadResponder,
    ResponseGenerationError,
)
from app.agents.lead_qualification.schemas import (
    ConversationMessage,
    LeadExtraction,
    LeadInformation,
    QualificationContext,
    ResponseContext,
)
from app.agents.lead_qualification.state import AgentState
from app.domain.leads.entities import Lead
from app.domain.leads.enums import QualificationStatus
from app.domain.leads.rules import (
    QualificationResult,
    qualify_lead,
)

logger = structlog.get_logger(__name__)


class LeadQualificationNodes:
    def __init__(
        self, extractor: LeadExtractor, responder: LeadResponder | None = None
    ) -> None:
        self.extractor = extractor
        self.responder = responder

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

    def prepare_response_context(
        self,
        state: AgentState,
    ) -> dict[str, ResponseContext]:
        messages = state["messages"]
        lead = state["lead"]
        result = state["qualification_result"]

        # Validate required state

        if result is None:
            raise ValueError("Qualification result is missing")

        if not messages:
            raise ValueError("Conversation messages are missing")

        if not isinstance(messages[-1], HumanMessage):
            raise ValueError("Latest message must be a customer message")

        current_message = messages[-1].content

        if not isinstance(current_message, str):
            raise ValueError("Expected a text customer message")

        # Prepare conversation history

        conversation_history: list[ConversationMessage] = []

        for message in messages[:-1]:
            if not isinstance(message.content, str):
                raise ValueError("Expected text conversation history")

            if isinstance(message, HumanMessage):
                conversation_history.append(
                    ConversationMessage(
                        role="human",
                        content=message.content,
                    )
                )

            elif isinstance(message, AIMessage):
                conversation_history.append(
                    ConversationMessage(
                        role="ai",
                        content=message.content,
                    )
                )

            else:
                raise ValueError("Unsupported conversation message type")

        # Prepare customer-facing lead information

        lead_information = LeadInformation(
            requirement=lead.requirement,
            budget=lead.budget,
            currency=lead.currency,
            location=lead.location,
            timeline_days=lead.timeline_days,
        )

        # Prepare qualification context

        qualification = QualificationContext.model_validate(
            {
                "status": result.status,
                "missing_fields": result.missing_fields,
                "reasons": result.reasons,
            }
        )

        # Select a maximum of two missing fields

        fields_to_ask = (
            qualification.missing_fields[:2]
            if result.status == QualificationStatus.PENDING
            else []
        )

        # Construct response context

        context = ResponseContext(
            conversation_history=conversation_history,
            current_message=current_message,
            lead_information=lead_information,
            qualification=qualification,
            fields_to_ask=fields_to_ask,
        )

        return {"response_context": context}

    def _generate_fallback_response(
        self,
        context: ResponseContext,
    ) -> AIMessage:

        status = context.qualification.status

        if status == QualificationStatus.PENDING:
            question_mapping = {
                "requirement": ("What type of property are you looking for?"),
                "budget": "What is your budget?",
                "currency": "Which currency is your budget in?",
                "location": "Which location do you prefer?",
                "timeline_days": ("When are you planning to purchase the property?"),
            }

            questions = [question_mapping[field] for field in context.fields_to_ask]

            response = (
                " ".join(questions) or "Could you clarify your property requirements?"
            )

        elif status == QualificationStatus.QUALIFIED:
            response = (
                "Thank you for sharing your requirements. "
                "Based on your latest information, "
                "your requirements meet our initial "
                "qualification criteria."
            )

        elif status == QualificationStatus.UNQUALIFIED:
            reason_mapping = {
                "budget_below_minimum": (
                    "Your current budget is below our minimum qualification criterion."
                ),
                "currency_mismatch": (
                    "Your budget currency does not match our supported currency."
                ),
                "unsupported_location": (
                    "Your preferred location is outside our supported locations."
                ),
                "timeline_exceeds_limit": (
                    "Your purchase timeline is outside "
                    "our current qualification criteria."
                ),
            }
            explanations = [
                reason_mapping[reason]
                for reason in context.qualification.reasons
                if reason in reason_mapping
            ]
            explanation = " ".join(explanations)
            response = (
                "Thank you for sharing your requirements. "
                "Based on your latest information, "
                "your requirements do not currently meet "
                "our initial qualification criteria. "
                f"{explanation + ' ' if explanation else ''}"
                "If your requirements change, "
                "we can reassess your qualification."
            )

        else:
            raise ValueError(f"Unsupported qualification status: {status}")

        return AIMessage(content=response)

    def generate_response(
        self,
        state: AgentState,
    ) -> dict[str, list[AIMessage]]:

        context = state["response_context"]

        if context is None:
            raise ValueError("Response context is missing")

        status = context.qualification.status

        # Deterministic business decision communication
        if status in (
            QualificationStatus.QUALIFIED,
            QualificationStatus.UNQUALIFIED,
        ):
            response = self._generate_fallback_response(context)

            return {
                "messages": [response],
            }

        # LLM-powered information collection
        if self.responder is None:
            raise ValueError("Lead responder is not configured")

        try:
            response = self.responder.generate(context)

        except ResponseGenerationError:
            logger.warning(
                "response_generation_failed",
                qualification_status=status.value,
                fallback_used=True,
            )

            response = self._generate_fallback_response(context)

        return {
            "messages": [response],
        }
