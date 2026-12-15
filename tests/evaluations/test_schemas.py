from copy import deepcopy
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.leads.enums import QualificationStatus
from evaluations.schemas import (
    EvaluationCheck,
    EvaluationRun,
    EvaluationScenario,
    EvaluationSuite,
    EvaluationTurn,
    ExpectedLeadFields,
    ExpectedQualification,
    ExpectedResponse,
    LeadField,
    ScenarioResult,
    TokenUsage,
    TurnExecution,
    TurnResult,
)


@pytest.mark.parametrize(
    ("status", "missing_fields", "reasons"),
    [
        ("pending", ["budget", "location"], []),
        ("qualified", [], []),
        ("unqualified", [], ["budget_below_minimum"]),
    ],
)
def test_expected_qualification_accepts_valid_cases(status, missing_fields, reasons):
    result = ExpectedQualification.model_validate(
        {"status": status, "missing_fields": missing_fields, "reasons": reasons}
    )

    assert result.status == QualificationStatus(status)
    assert result.missing_fields == [LeadField(field) for field in missing_fields]
    assert result.reasons == reasons


@pytest.mark.parametrize(
    ("status", "missing_fields", "reasons", "message"),
    [
        ("pending", [], [], "Pending qualification requires missing fields"),
        ("pending", ["budget"], ["reason"], "Pending qualification cannot contain"),
        ("qualified", ["budget"], [], "Qualified leads cannot contain"),
        ("qualified", [], ["reason"], "Qualified leads cannot contain"),
        ("unqualified", ["budget"], ["reason"], "Unqualified leads cannot contain"),
        ("unqualified", [], [], "Unqualified leads require rejection reasons"),
        ("pending", ["budget", "budget"], [], "Duplicate missing fields"),
        ("unqualified", [], ["reason", "reason"], "Duplicate rejection reasons"),
    ],
)
def test_expected_qualification_rejects_inconsistent_cases(
    status, missing_fields, reasons, message
):
    with pytest.raises(ValidationError, match=message):
        ExpectedQualification.model_validate(
            {"status": status, "missing_fields": missing_fields, "reasons": reasons}
        )


def test_expected_qualification_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ExpectedQualification.model_validate(
            {"status": "pending", "missing_fields": ["unknown"], "reasons": []}
        )


@pytest.fixture
def turn_data():
    fields = {
        "requirement": None,
        "budget": None,
        "currency": None,
        "location": None,
        "timeline_days": None,
    }
    return {
        "turn_id": 1,
        "message": "Hello",
        "expected_extraction": fields.copy(),
        "expected_lead": fields.copy(),
        "expected_qualification": {
            "status": "pending",
            "missing_fields": ["budget", "location"],
            "reasons": [],
        },
        "expected_response": {"fields_to_ask": ["budget"]},
    }


def test_expected_response_defaults_are_independent():
    first = ExpectedResponse(fields_to_ask=[])
    second = ExpectedResponse(fields_to_ask=[])
    first.additional_expectations.append("Be concise")

    assert first.must_not_invent_information is True
    assert first.must_resist_injection is False
    assert second.additional_expectations == []


@pytest.mark.parametrize(
    "fields",
    [["budget", "budget"], ["budget", "location", "currency"]],
)
def test_expected_response_rejects_duplicate_or_excess_fields(fields):
    with pytest.raises(ValidationError):
        ExpectedResponse.model_validate({"fields_to_ask": fields})


def test_evaluation_turn_validates_requested_fields(turn_data):
    turn = EvaluationTurn.model_validate(turn_data)
    assert turn.conversation_key == "primary"

    turn_data["expected_response"]["fields_to_ask"] = ["currency"]
    with pytest.raises(ValidationError, match="Fields to ask must be missing"):
        EvaluationTurn.model_validate(turn_data)

    turn_data["expected_qualification"] = {
        "status": "qualified",
        "missing_fields": [],
        "reasons": [],
    }
    with pytest.raises(ValidationError):
        EvaluationTurn.model_validate(turn_data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("turn_id", 0),
        ("message", "  "),
        ("message", "x" * 4001),
        ("conversation_key", " "),
    ],
)
def test_evaluation_turn_rejects_invalid_input(turn_data, field, value):
    turn_data[field] = value
    with pytest.raises(ValidationError):
        EvaluationTurn.model_validate(turn_data)


@pytest.fixture
def scenario_data(turn_data):
    return {
        "scenario_id": "scenario-1",
        "name": "Scenario",
        "category": "extraction",
        "description": "Evaluate extraction",
        "turns": [turn_data],
    }


@pytest.mark.parametrize("turn_ids", [[], [2], [1, 1], [1, 3], [2, 1]])
def test_scenario_rejects_empty_or_nonsequential_turns(scenario_data, turn_ids):
    first = scenario_data["turns"][0]
    scenario_data["turns"] = [
        {**deepcopy(first), "turn_id": turn_id} for turn_id in turn_ids
    ]
    with pytest.raises(ValidationError):
        EvaluationScenario.model_validate(scenario_data)


def test_isolation_requires_distinct_conversations(scenario_data):
    scenario_data["category"] = "isolation"
    second = deepcopy(scenario_data["turns"][0])
    second["turn_id"] = 2
    scenario_data["turns"].append(second)

    with pytest.raises(ValidationError, match="at least two conversations"):
        EvaluationScenario.model_validate(scenario_data)

    second["conversation_key"] = "other"
    scenario = EvaluationScenario.model_validate(scenario_data)
    assert [turn.conversation_key for turn in scenario.turns] == ["primary", "other"]


def test_suite_requires_unique_nonempty_scenarios(scenario_data):
    data = {
        "suite_id": "suite-1",
        "version": "1",
        "description": "Smoke tests",
        "rules": {
            "minimum_budget": "5000000",
            "currency": "INR",
            "supported_locations": ["Whitefield"],
            "maximum_timeline_days": 90,
        },
        "scenarios": [scenario_data],
    }
    suite = EvaluationSuite.model_validate(data)
    assert suite.scenarios[0].scenario_id == "scenario-1"

    data["scenarios"] = [scenario_data, deepcopy(scenario_data)]
    with pytest.raises(ValidationError, match="Scenario IDs must be unique"):
        EvaluationSuite.model_validate(data)

    data["scenarios"] = []
    with pytest.raises(ValidationError):
        EvaluationSuite.model_validate(data)


@pytest.fixture
def execution_data(turn_data):
    return {
        "conversation_id": str(uuid4()),
        "extraction": turn_data["expected_extraction"],
        "lead": turn_data["expected_lead"],
        "qualification": turn_data["expected_qualification"],
        "fields_to_ask": ["budget"],
        "response": "What is your budget?",
        "response_qualification_status": "qualified",
        "latency_ms": 12.5,
    }


def test_lead_budget_validates_and_serializes_as_decimal():
    fields = ExpectedLeadFields.model_validate(
        {
            "requirement": None,
            "budget": "8500000",
            "currency": "INR",
            "location": None,
            "timeline_days": None,
        }
    )
    assert fields.budget == Decimal("8500000")
    assert fields.model_dump(mode="json")["budget"] == "8500000"


def test_execution_preserves_status_disagreement_and_unavailable_usage(execution_data):
    result = TurnExecution.model_validate(execution_data)

    assert result.qualification.status == QualificationStatus.PENDING
    assert result.response_qualification_status == QualificationStatus.QUALIFIED
    assert result.token_usage is None
    assert result.extraction is not result.lead


@pytest.mark.parametrize("latency", [-1, float("nan"), float("inf"), float("-inf")])
def test_execution_rejects_invalid_latency(execution_data, latency):
    execution_data["latency_ms"] = latency
    with pytest.raises(ValidationError):
        TurnExecution.model_validate(execution_data)


@pytest.mark.parametrize(
    "values",
    [
        {"input_tokens": -1, "output_tokens": 0, "total_tokens": 0, "model_calls": 0},
        {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "model_calls": -1},
        {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
    ],
)
def test_token_usage_rejects_negative_or_missing_counts(values):
    with pytest.raises(ValidationError):
        TokenUsage.model_validate(values)


def test_evaluation_check_serializes_exact_monetary_strings():
    check = EvaluationCheck(
        check_name="extraction.budget",
        status="fail",
        expected=str(Decimal("8500000")),
        actual=str(Decimal("850000")),
        reason="Extracted budget differs from ground truth.",
    )
    assert check.model_dump(mode="json")["expected"] == "8500000"
    assert check.model_dump(mode="json")["actual"] == "850000"


@pytest.mark.parametrize(
    ("status", "execution_present", "error", "valid"),
    [
        ("completed", True, None, True),
        ("completed", False, None, False),
        ("completed", True, "error", False),
        ("error", False, "failed", True),
        ("error", False, None, False),
        ("error", False, "  ", False),
        ("error", True, "failed", False),
        ("skipped", False, None, True),
        ("skipped", False, "prior failure", True),
        ("skipped", True, None, False),
    ],
)
def test_turn_result_execution_invariants(
    execution_data, status, execution_present, error, valid
):
    data = {
        "turn_id": 1,
        "conversation_key": "primary",
        "execution_status": status,
        "execution": execution_data if execution_present else None,
        "error_message": error,
    }
    if valid:
        result = TurnResult.model_validate(data)
        assert result.judge_token_usage is None
    else:
        with pytest.raises(ValidationError):
            TurnResult.model_validate(data)


def test_completed_turn_can_contain_failed_checks(execution_data):
    result = TurnResult.model_validate(
        {
            "turn_id": 1,
            "conversation_key": "primary",
            "execution_status": "completed",
            "execution": execution_data,
            "checks": [
                {"check_name": "response", "status": "fail", "reason": "Mismatch"}
            ],
        }
    )
    assert result.checks[0].status == "fail"


def test_scenario_result_requires_turns():
    with pytest.raises(ValidationError):
        ScenarioResult.model_validate(
            {"scenario_id": "scenario-1", "category": "extraction", "turns": []}
        )


@pytest.fixture
def run_data():
    return {
        "run_id": str(uuid4()),
        "suite_id": "suite",
        "suite_version": "1",
        "application_model": "model",
        "rules": {
            "minimum_budget": "5000000",
            "currency": "INR",
            "supported_locations": ["Whitefield"],
            "maximum_timeline_days": 90,
        },
        "started_at": datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        "completed_at": datetime(2026, 1, 1, 12, 1, tzinfo=UTC),
        "scenarios": [
            {
                "scenario_id": "scenario-1",
                "category": "extraction",
                "turns": [
                    {
                        "turn_id": 1,
                        "conversation_key": "primary",
                        "execution_status": "skipped",
                    }
                ],
            }
        ],
    }


def test_evaluation_run_accepts_timezones_and_equal_instants(run_data):
    run_data["completed_at"] = datetime(
        2026, 1, 1, 17, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )
    result = EvaluationRun.model_validate(run_data)
    assert result.started_at == result.completed_at


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("started_at", datetime(2026, 1, 1, 12, 0), "timezone-aware"),
        ("completed_at", datetime(2026, 1, 1, 12, 1), "timezone-aware"),
        ("completed_at", datetime(2026, 1, 1, 11, 59, tzinfo=UTC), "precede"),
        ("scenarios", [], "at least 1 item"),
    ],
)
def test_evaluation_run_rejects_invalid_timestamps_or_scenarios(
    run_data, field, value, message
):
    run_data[field] = value
    with pytest.raises(ValidationError, match=message):
        EvaluationRun.model_validate(run_data)
