from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.agents.lead_qualification.schemas import LeadExtraction
from app.domain.leads.entities import Lead
from app.domain.leads.enums import (
    LeadSource,
    LeadStatus,
    QualificationStatus,
)
from app.domain.leads.rules import QualificationResult, QualificationRules
from app.agents.lead_qualification.schemas import (
    ConversationMessage,
    LeadExtraction,
    LeadInformation,
    QualificationContext,
    ResponseContext,
)



def create_checkpointer() -> InMemorySaver:

    serializer = JsonPlusSerializer(
        allowed_msgpack_modules=[
            Lead,
            LeadSource,
            LeadStatus,
            QualificationStatus,
            QualificationRules,
            QualificationResult,
            LeadExtraction,
            ConversationMessage,
            LeadInformation,
            QualificationContext,
            ResponseContext,
        ],
        pickle_fallback=False,
    )

    return InMemorySaver(serde=serializer)
