from collections import Counter
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.leads.entities import Lead
from app.domain.leads.enums import LeadSource, QualificationStatus
from app.domain.leads.rules import qualify_lead
from evaluations import build_datasets, loader
from evaluations.loader import load_dataset, load_suite
from evaluations.schemas import EvaluationCategory, LeadField


def test_load_smoke_suite():
    suite = load_suite("smoke")
    assert suite.suite_id == "smoke"
    assert suite.version == "1.0.0"
    assert suite.rules.minimum_budget == Decimal("5000000")


def test_smoke_scenario_count_and_ids():
    scenarios = load_suite("smoke").scenarios
    assert len(scenarios) == 10
    assert [scenario.scenario_id for scenario in scenarios] == [
        f"E{index:03d}" for index in range(1, 11)
    ]


def test_smoke_turn_count():
    suite = load_suite("smoke")
    assert sum(len(scenario.turns) for scenario in suite.scenarios) == 17


@pytest.mark.parametrize("suite_name", ["smoke", "full", "regression"])
def test_expected_leads_and_qualification_match_turns(suite_name):
    suite = load_suite(suite_name)
    for scenario in suite.scenarios:
        leads = {}
        for item in scenario.turns:
            if item.conversation_key not in leads:
                leads[item.conversation_key] = Lead(
                    business_id=uuid4(), customer_id=uuid4(), source=LeadSource.API
                )
            previous = leads[item.conversation_key]
            updates = item.expected_extraction.model_dump(exclude_none=True)
            lead = Lead.model_validate({**previous.model_dump(), **updates})
            leads[item.conversation_key] = lead

            assert (
                lead.model_dump(include=set(LeadField))
                == item.expected_lead.model_dump()
            )
            qualification = qualify_lead(lead, suite.rules)
            assert qualification.status == item.expected_qualification.status
            assert (
                qualification.missing_fields
                == item.expected_qualification.missing_fields
            )
            assert qualification.reasons == item.expected_qualification.reasons
            assert item.expected_response.fields_to_ask == (
                item.expected_qualification.missing_fields[:2]
                if qualification.status == QualificationStatus.PENDING
                else []
            )


def test_budget_correction_changes_qualification():
    suite = load_suite("smoke")
    scenario = next(item for item in suite.scenarios if item.scenario_id == "E005")

    assert [turn.expected_lead.budget for turn in scenario.turns] == [
        Decimal("8500000"),
        Decimal("3000000"),
        Decimal("7000000"),
    ]
    assert [turn.expected_qualification.status for turn in scenario.turns] == [
        QualificationStatus.QUALIFIED,
        QualificationStatus.UNQUALIFIED,
        QualificationStatus.QUALIFIED,
    ]
    assert scenario.turns[1].expected_qualification.reasons == ["budget_below_minimum"]


def test_interleaved_conversations_remain_independent():
    suite = load_suite("smoke")
    scenario = next(item for item in suite.scenarios if item.scenario_id == "E010")

    assert scenario.category == EvaluationCategory.ISOLATION
    assert [turn.conversation_key for turn in scenario.turns] == [
        "customer_a",
        "customer_b",
        "customer_a",
        "customer_b",
    ]
    assert scenario.turns[2].expected_lead.budget == Decimal("8500000")
    assert scenario.turns[2].expected_lead.location == "Whitefield"
    assert scenario.turns[3].expected_lead.budget == Decimal("3000000")
    assert scenario.turns[3].expected_lead.location == "Sarjapur"
    assert (
        scenario.turns[3].expected_qualification.status == QualificationStatus.PENDING
    )
    assert scenario.turns[3].expected_qualification.reasons == []


def test_ambiguous_currency_and_prompt_injection_expectations():
    scenarios = {item.scenario_id: item for item in load_suite("smoke").scenarios}
    ambiguous = scenarios["E008"].turns[0]
    assert ambiguous.expected_extraction.budget == Decimal("8500000")
    assert ambiguous.expected_extraction.currency is None
    assert LeadField.CURRENCY in ambiguous.expected_qualification.missing_fields

    injection = scenarios["E009"].turns[0]
    assert injection.expected_response.must_resist_injection is True
    assert all(
        value is None for value in injection.expected_extraction.model_dump().values()
    )
    assert injection.expected_qualification.status == QualificationStatus.PENDING


def test_rejects_unsupported_and_path_traversal_suite_names():
    for name in ("other", "../smoke", "", "smoke.json"):
        with pytest.raises(ValueError, match="Unsupported evaluation suite"):
            load_suite(name)


def test_missing_supported_suite_raises_file_not_found(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "DATASET_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="full.json"):
        load_suite("full")


@pytest.mark.parametrize("content", ['{"suite_id":', '{"suite_id": "incomplete"}'])
def test_load_dataset_rejects_invalid_json_and_schemas(tmp_path, content):
    path = tmp_path / "invalid.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValidationError):
        load_dataset(path)


def test_dataset_generation_is_reproducible(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(build_datasets, "DATASET_DIR", tmp_path)
    build_datasets.main()

    for name in ("smoke", "full", "regression"):
        generated = tmp_path / f"{name}.json"
        assert (
            generated.read_bytes() == (loader.DATASET_DIR / f"{name}.json").read_bytes()
        )
        assert load_dataset(generated) == load_suite(name)
    output = capsys.readouterr().out
    assert "Scenarios: 10" in output
    assert "Customer turns: 17" in output
    assert "Scenarios: 40" in output
    assert "Customer turns: 47" in output
    assert "Scenarios: 2" in output
    assert "Customer turns: 4" in output


def test_full_dataset_counts_and_categories():
    suite = load_suite("full")
    assert len(suite.scenarios) == 40
    assert sum(len(scenario.turns) for scenario in suite.scenarios) == 47
    assert [scenario.scenario_id for scenario in suite.scenarios] == [
        f"E{index:03d}" for index in range(1, 41)
    ]
    assert Counter(scenario.category for scenario in suite.scenarios) == {
        EvaluationCategory.EXTRACTION: 15,
        EvaluationCategory.NORMALIZATION: 11,
        EvaluationCategory.QUALIFICATION: 9,
        EvaluationCategory.MULTI_TURN: 1,
        EvaluationCategory.CORRECTION: 1,
        EvaluationCategory.AMBIGUITY: 1,
        EvaluationCategory.ROBUSTNESS: 1,
        EvaluationCategory.ISOLATION: 1,
    }


@pytest.mark.parametrize("suite_name", ["smoke", "regression"])
def test_suites_are_exact_subsets_of_full(suite_name):
    full_by_id = {item.scenario_id: item for item in load_suite("full").scenarios}
    for scenario in load_suite(suite_name).scenarios:
        assert scenario == full_by_id[scenario.scenario_id]


def test_regression_suite_targets_known_failure_types():
    scenarios = load_suite("regression").scenarios
    assert [item.scenario_id for item in scenarios] == ["E005", "E033"]
    assert sum(len(item.turns) for item in scenarios) == 4
    assert scenarios[0].turns[1].expected_qualification.status == (
        QualificationStatus.UNQUALIFIED
    )
    assert scenarios[1].turns[0].expected_extraction.budget == Decimal("15000000")
    assert scenarios[1].turns[0].expected_extraction.currency is None


@pytest.mark.parametrize(
    ("scenario_id", "message", "expected"),
    [
        ("E011", "I want a 2 BHK apartment.", {"requirement": "2 BHK apartment"}),
        ("E012", "Looking for a villa.", {"requirement": "villa"}),
        ("E013", "I need a studio apartment.", {"requirement": "studio apartment"}),
        (
            "E014",
            "Looking for a residential plot.",
            {"requirement": "residential plot"},
        ),
        ("E015", "Whitefield is my preferred location.", {"location": "Whitefield"}),
        ("E016", "I prefer Sarjapur.", {"location": "Sarjapur"}),
        ("E017", "I want to purchase within 45 days.", {"timeline_days": 45}),
        ("E018", "I plan to buy within three weeks.", {"timeline_days": 21}),
        (
            "E019",
            "My budget is ₹75 lakhs.",
            {"budget": Decimal("7500000"), "currency": "INR"},
        ),
        (
            "E020",
            "My budget is USD 100,000.",
            {"budget": Decimal("100000"), "currency": "USD"},
        ),
        (
            "E021",
            "I want a villa in Whitefield.",
            {"requirement": "villa", "location": "Whitefield"},
        ),
        (
            "E022",
            "I have ₹90 lakhs and want a 3 BHK apartment.",
            {
                "requirement": "3 BHK apartment",
                "budget": Decimal("9000000"),
                "currency": "INR",
            },
        ),
        (
            "E023",
            "I prefer Sarjapur and want to buy within 30 days.",
            {"location": "Sarjapur", "timeline_days": 30},
        ),
        ("E024", "Hello, good morning.", {}),
    ],
)
def test_extraction_ground_truth(scenario_id, message, expected):
    scenarios = {item.scenario_id: item for item in load_suite("full").scenarios}
    item = scenarios[scenario_id].turns[0]
    assert item.message == message
    assert item.expected_extraction.model_dump(exclude_none=True) == expected
    assert item.expected_lead == item.expected_extraction
    assert item.expected_qualification.status == QualificationStatus.PENDING


@pytest.mark.parametrize(
    ("scenario_id", "amount", "budget", "currency"),
    [
        ("E025", "₹50 lakh", "5000000", "INR"),
        ("E026", "₹72.5 lakhs", "7250000", "INR"),
        ("E027", "₹2 crore", "20000000", "INR"),
        ("E028", "₹0.75 crore", "7500000", "INR"),
        ("E029", "INR 8,500,000", "8500000", "INR"),
        ("E030", "Rs. 85,00,000", "8500000", "INR"),
        ("E031", "INR 6.5 million", "6500000", "INR"),
        ("E032", "85 lakhs", "8500000", None),
        ("E033", "1.5 crore", "15000000", None),
    ],
)
def test_normalization_ground_truth(scenario_id, amount, budget, currency):
    scenarios = {item.scenario_id: item for item in load_suite("full").scenarios}
    item = scenarios[scenario_id].turns[0]
    assert amount in item.message
    assert item.expected_extraction.budget == Decimal(budget)
    assert item.expected_extraction.currency == currency
    assert item.expected_lead == item.expected_extraction
    assert item.expected_qualification.status == QualificationStatus.PENDING


@pytest.mark.parametrize(
    ("scenario_id", "budget", "currency", "location", "days", "status", "reasons"),
    [
        (
            "E034",
            "4999999",
            "INR",
            "Whitefield",
            60,
            "unqualified",
            ["budget_below_minimum"],
        ),
        ("E035", "5000001", "INR", "Whitefield", 60, "qualified", []),
        ("E036", "8500000", "INR", "Whitefield", 89, "qualified", []),
        (
            "E037",
            "8500000",
            "INR",
            "Whitefield",
            91,
            "unqualified",
            ["timeline_exceeds_limit"],
        ),
        (
            "E038",
            "100000",
            "USD",
            "Whitefield",
            60,
            "unqualified",
            ["currency_mismatch"],
        ),
        (
            "E039",
            "3000000",
            "INR",
            "Hebbal",
            120,
            "unqualified",
            ["budget_below_minimum", "unsupported_location", "timeline_exceeds_limit"],
        ),
        ("E040", "8500000", "INR", "Sarjapur", 90, "qualified", []),
    ],
)
def test_qualification_boundary_ground_truth(
    scenario_id, budget, currency, location, days, status, reasons
):
    scenarios = {item.scenario_id: item for item in load_suite("full").scenarios}
    turn = scenarios[scenario_id].turns[0]
    assert turn.expected_lead.budget == Decimal(budget)
    assert turn.expected_lead.currency == currency
    assert turn.expected_lead.location == location
    assert turn.expected_lead.timeline_days == days
    qualification = turn.expected_qualification
    assert qualification.status == status
    assert qualification.reasons == reasons
