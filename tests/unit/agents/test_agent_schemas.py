import pytest
from pydantic import ValidationError

from app.agents.lead_qualification.schemas import (
    LeadInformation,
    QualificationContext,
    ResponseContext,
)
from app.domain.leads.enums import QualificationStatus


def test_response_context_accepts_qualification_status() -> None:
    context = ResponseContext(
        conversation_history=[],
        current_message="Hello",
        lead_information=LeadInformation(),
        qualification=QualificationContext(status=QualificationStatus.PENDING),
        fields_to_ask=["budget"],
    )

    assert context.qualification.status == QualificationStatus.PENDING
    assert context.model_dump(mode="json")["fields_to_ask"] == ["budget"]


def test_response_context_rejects_unknown_fields_to_ask() -> None:
    with pytest.raises(ValidationError):
        ResponseContext.model_validate(
            {
                "conversation_history": [],
                "current_message": "Hello",
                "lead_information": {},
                "qualification": {"status": "pending"},
                "fields_to_ask": ["unknown"],
            }
        )
