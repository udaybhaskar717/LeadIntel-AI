from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.agents.lead_qualification.prompts import RESPONSE_GENERATION_SYSTEM_PROMPT
from app.agents.lead_qualification.schemas import ResponseContext


class ResponseGenerationError(RuntimeError):
    """Raised when response generation fails."""


class LeadResponder:
    def __init__(self, model: BaseChatModel) -> None:
        self.model = model

    def generate(self, context: ResponseContext) -> AIMessage:
        prompt = [
            SystemMessage(content=RESPONSE_GENERATION_SYSTEM_PROMPT),
            HumanMessage(content=context.model_dump_json()),
        ]
        try:
            response = self.model.invoke(prompt)
        except Exception as exc:
            raise ResponseGenerationError(
                "Customer response generation failed"
            ) from exc

        if not isinstance(response, AIMessage):
            raise ResponseGenerationError("Unexpected response message type")
        if response.tool_calls or response.invalid_tool_calls:
            raise ResponseGenerationError("Unexpected tool calls")
        if not isinstance(response.content, str):
            raise ResponseGenerationError("Expected a text response")
        if not response.content.strip():
            raise ResponseGenerationError("Generated response is empty")
        return response
