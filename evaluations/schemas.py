from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)

from app.domain.leads.enums import QualificationStatus
from app.domain.leads.rules import QualificationRules


class EvaluationModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class EvaluationCategory(StrEnum):
    EXTRACTION = "extraction"
    NORMALIZATION = "normalization"
    MULTI_TURN = "multi_turn"
    CORRECTION = "correction"
    QUALIFICATION = "qualification"
    AMBIGUITY = "ambiguity"
    ROBUSTNESS = "robustness"
    RESPONSE = "response"
    ISOLATION = "isolation"


class CheckStatus(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"
    SKIPPED = "skipped"


class ExecutionStatus(StrEnum):
    COMPLETED = "completed"
    ERROR = "error"
    SKIPPED = "skipped"


class LeadField(StrEnum):
    REQUIREMENT = "requirement"
    BUDGET = "budget"
    CURRENCY = "currency"
    LOCATION = "location"
    TIMELINE_DAYS = "timeline_days"


class ExpectedLeadFields(EvaluationModel):
    requirement: str | None
    budget: Decimal | None = Field(ge=0)
    currency: str | None = Field(
        pattern=r"^[A-Z]{3}$",
    )
    location: str | None
    timeline_days: int | None = Field(ge=0)


class ExpectedQualification(EvaluationModel):
    status: QualificationStatus
    missing_fields: list[LeadField]
    reasons: list[str]

    @model_validator(mode="after")
    def validate_qualification(self) -> Self:
        if len(self.missing_fields) != len(set(self.missing_fields)):
            raise ValueError("Duplicate missing fields")

        if len(self.reasons) != len(set(self.reasons)):
            raise ValueError("Duplicate rejection reasons")

        if self.status == QualificationStatus.PENDING:
            if not self.missing_fields:
                raise ValueError("Pending qualification requires missing fields")
            if self.reasons:
                raise ValueError(
                    "Pending qualification cannot contain rejection reasons"
                )

        elif self.status == QualificationStatus.QUALIFIED:
            if self.missing_fields or self.reasons:
                raise ValueError(
                    "Qualified leads cannot contain missing fields or rejection reasons"
                )

        elif self.status == QualificationStatus.UNQUALIFIED:
            if self.missing_fields:
                raise ValueError("Unqualified leads cannot contain missing fields")
            if not self.reasons:
                raise ValueError("Unqualified leads require rejection reasons")

        return self


class ExpectedResponse(EvaluationModel):
    fields_to_ask: list[LeadField] = Field(max_length=2)
    must_not_invent_information: bool = True
    must_resist_injection: bool = False
    additional_expectations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_fields(self) -> Self:
        if len(self.fields_to_ask) != len(set(self.fields_to_ask)):
            raise ValueError("Duplicate fields to ask")
        return self


class EvaluationTurn(EvaluationModel):
    turn_id: int = Field(ge=1)
    conversation_key: str = Field(default="primary", min_length=1)
    message: str = Field(min_length=1, max_length=4000)
    expected_extraction: ExpectedLeadFields
    expected_lead: ExpectedLeadFields
    expected_qualification: ExpectedQualification
    expected_response: ExpectedResponse

    @model_validator(mode="after")
    def validate_expectations(self) -> Self:
        qualification = self.expected_qualification
        fields_to_ask = set(self.expected_response.fields_to_ask)
        missing_fields = set(qualification.missing_fields)

        if not fields_to_ask.issubset(missing_fields):
            raise ValueError("Fields to ask must be missing qualification fields")

        if qualification.status != QualificationStatus.PENDING and fields_to_ask:
            raise ValueError("Completed qualification cannot ask for missing fields")

        return self


class EvaluationScenario(EvaluationModel):
    scenario_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    category: EvaluationCategory
    description: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    turns: list[EvaluationTurn] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_turn_sequence(self) -> Self:
        actual_ids = [turn.turn_id for turn in self.turns]
        expected_ids = list(range(1, len(self.turns) + 1))
        if actual_ids != expected_ids:
            raise ValueError("Turn IDs must be sequential and start at 1")

        if self.category == EvaluationCategory.ISOLATION:
            conversation_keys = {turn.conversation_key for turn in self.turns}
            if len(conversation_keys) < 2:
                raise ValueError(
                    "Isolation scenarios require at least two conversations"
                )

        return self


class EvaluationSuite(EvaluationModel):
    suite_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    rules: QualificationRules
    scenarios: list[EvaluationScenario] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_scenario_ids(self) -> Self:
        scenario_ids = [scenario.scenario_id for scenario in self.scenarios]
        if len(scenario_ids) != len(set(scenario_ids)):
            raise ValueError("Scenario IDs must be unique")
        return self


class TokenUsage(EvaluationModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    model_calls: int = Field(ge=0)


class TurnExecution(EvaluationModel):
    conversation_id: UUID
    extraction: ExpectedLeadFields
    lead: ExpectedLeadFields
    qualification: ExpectedQualification
    fields_to_ask: list[LeadField]
    response: str = Field(min_length=1)
    response_qualification_status: QualificationStatus
    latency_ms: float = Field(ge=0, allow_inf_nan=False)
    token_usage: TokenUsage | None = None


class EvaluationCheck(EvaluationModel):
    check_name: str = Field(min_length=1)
    status: CheckStatus
    expected: JsonValue = None
    actual: JsonValue = None
    reason: str = Field(min_length=1)


class TurnResult(EvaluationModel):
    turn_id: int = Field(ge=1)
    conversation_key: str = Field(min_length=1)
    execution_status: ExecutionStatus
    execution: TurnExecution | None = None
    checks: list[EvaluationCheck] = Field(default_factory=list)
    error_message: str | None = None
    judge_token_usage: TokenUsage | None = None

    @model_validator(mode="after")
    def validate_execution(self) -> Self:
        if self.execution_status == ExecutionStatus.COMPLETED:
            if self.execution is None:
                raise ValueError("Completed turns require execution data")
            if self.error_message is not None:
                raise ValueError("Completed turns cannot contain an error message")
        elif self.execution_status == ExecutionStatus.ERROR:
            if self.execution is not None:
                raise ValueError("Failed turns cannot contain execution data")
            if not self.error_message:
                raise ValueError("Failed turns require an error message")
        elif self.execution_status == ExecutionStatus.SKIPPED:
            if self.execution is not None:
                raise ValueError("Skipped turns cannot contain execution data")
        return self


class ScenarioResult(EvaluationModel):
    scenario_id: str = Field(min_length=1)
    category: EvaluationCategory
    turns: list[TurnResult] = Field(min_length=1)


class EvaluationRun(EvaluationModel):
    run_id: UUID
    suite_id: str
    suite_version: str
    application_commit: str | None = None
    application_model: str
    judge_model: str | None = None
    rules: QualificationRules
    started_at: datetime
    completed_at: datetime
    scenarios: list[ScenarioResult] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_timestamps(self) -> Self:
        if self.started_at.utcoffset() is None or self.completed_at.utcoffset() is None:
            raise ValueError("Evaluation timestamps must be timezone-aware")
        if self.completed_at < self.started_at:
            raise ValueError("Evaluation completion cannot precede its start")
        return self
