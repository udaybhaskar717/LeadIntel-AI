from uuid import UUID, uuid4

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph

from app.agents.lead_qualification.extractor import ExtractionError
from app.agents.lead_qualification.schemas import LeadInformation
from app.agents.lead_qualification.state import create_initial_state
from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource
from app.domain.leads.rules import QualificationRules
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.exceptions import (
    ChatProcessingError,
    ConversationNotFoundError,
)


class ChatService:
    def __init__(
        self,
        graph: CompiledStateGraph,
        rules: QualificationRules,
        business_id: UUID,
    ) -> None:

        self.graph = graph
        self.rules = rules
        self.business_id = business_id

    def chat(
        self,
        request: ChatRequest,
    ) -> ChatResponse:

        is_new_conversation = request.conversation_id is None

        conversation_id = request.conversation_id or uuid4()

        config: RunnableConfig = {
            "configurable": {
                "thread_id": str(conversation_id),
            }
        }

        human_message = HumanMessage(
            content=request.message,
        )

        graph_input: dict[str, object]

        if is_new_conversation:
            lead = Lead(
                business_id=self.business_id,
                customer_id=uuid4(),
                source=LeadSource.API,
            )

            initial_state = create_initial_state(
                lead=lead,
                rules=self.rules.model_copy(deep=True),
            )

            initial_state["messages"] = [human_message]

            graph_input = dict(initial_state)

        else:
            snapshot = self.graph.get_state(config)

            if not snapshot.values:
                raise ConversationNotFoundError("Conversation not found")

            graph_input = {
                "messages": [human_message],
            }

        try:
            result = self.graph.invoke(
                graph_input,
                config=config,
            )

        except ExtractionError as exc:
            raise ChatProcessingError("Customer message processing failed") from exc

        messages = result["messages"]

        if not messages:
            raise RuntimeError("Graph returned no messages")

        latest_message = messages[-1]

        if not isinstance(latest_message, AIMessage):
            raise RuntimeError("Graph did not return an assistant message")

        if not isinstance(latest_message.content, str):
            raise RuntimeError("Expected a text assistant response")

        qualification_result = result["qualification_result"]

        if qualification_result is None:
            raise RuntimeError("Qualification result is missing")

        lead = result["lead"]
        return ChatResponse(
            conversation_id=conversation_id,
            message=latest_message.content,
            qualification_status=qualification_result.status,
            lead_information=LeadInformation(
                requirement=lead.requirement,
                budget=lead.budget,
                currency=lead.currency,
                location=lead.location,
                timeline_days=lead.timeline_days,
            ),
            missing_fields=qualification_result.missing_fields,
            qualification_reasons=qualification_result.reasons,
        )
