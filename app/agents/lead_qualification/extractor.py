from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    SystemMessage
)

import json


from app.agents.lead_qualification.prompts import LEAD_EXTRACTION_SYSTEM_PROMPT
from app.agents.lead_qualification.schemas import LeadExtraction

class ExtractionError(RuntimeError):
    """Exception raised for errors in lead information extraction."""

class LeadExtractor:

    def __init__(self, model: BaseChatModel)->None:

        self.structured_model = model.with_structured_output(LeadExtraction,method = "function_calling")

    def extract(self,messages: Sequence[BaseMessage])-> LeadExtraction:

        if not messages or not isinstance(messages[-1],HumanMessage):
            raise ValueError("Extraction requires a latest customer message")

        conversation_history = [
            {
                "role": message.type,
                "content": message.content,
            }
            for message in messages[:-1]
        ]

        extraction_input = {
            "conversation_history": conversation_history,
            "current_message": messages[-1].content,
        }

        prompt_messages = [
            SystemMessage(
                content=LEAD_EXTRACTION_SYSTEM_PROMPT
            ),
            HumanMessage(
                content=json.dumps(
                    extraction_input,
                    ensure_ascii=False,
                )
            ),
        ]

        try:
            result = self.structured_model.invoke(prompt_messages)

        except Exception as exec:
            raise ExtractionError("Failed to extract lead information") from exec

        if not isinstance(result, LeadExtraction):
            raise ExtractionError(
                "Unexpected extraction output"
            )
        return result