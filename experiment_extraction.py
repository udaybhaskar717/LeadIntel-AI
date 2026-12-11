from langchain_core.messages import HumanMessage

from app.core.llm import create_chat_model
from app.agents.lead_qualification.extractor import (
    LeadExtractor,
)


model = create_chat_model()

extractor = LeadExtractor(model)

messages = [
    HumanMessage(
        content=(
            "I am looking for a 3 BHK apartment "
            "in Whitefield. My budget is ₹85 lakhs "
            "and I want to purchase within two months."
        )
    )
]

result = extractor.extract(messages)

print(type(result))

print(result.model_dump_json(indent=4))