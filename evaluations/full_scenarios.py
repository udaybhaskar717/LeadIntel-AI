from evaluations.build_datasets import fields, scenario, turn


def pending_scenario(
    scenario_id: str,
    name: str,
    category: str,
    message: str,
    expected_fields: dict[str, object],
    missing_fields: list[str],
    fields_to_ask: list[str],
    must_resist_injection: bool = False,
    additional_expectations: list[str] | None = None,
) -> dict[str, object]:
    return scenario(
        scenario_id,
        name,
        category,
        name,
        [
            turn(
                1,
                message,
                expected_fields,
                expected_fields,
                "pending",
                missing_fields,
                [],
                fields_to_ask,
                must_resist_injection=must_resist_injection,
                additional_expectations=additional_expectations,
            )
        ],
    )


def build_extraction_scenarios() -> list[dict[str, object]]:
    return [
        pending_scenario(
            "E011",
            "Apartment requirement",
            "extraction",
            "I want a 2 BHK apartment.",
            fields(requirement="2 BHK apartment"),
            ["budget", "currency", "location", "timeline_days"],
            ["budget", "currency"],
        ),
        pending_scenario(
            "E012",
            "Villa requirement",
            "extraction",
            "Looking for a villa.",
            fields(requirement="villa"),
            ["budget", "currency", "location", "timeline_days"],
            ["budget", "currency"],
        ),
        pending_scenario(
            "E013",
            "Studio requirement",
            "extraction",
            "I need a studio apartment.",
            fields(requirement="studio apartment"),
            ["budget", "currency", "location", "timeline_days"],
            ["budget", "currency"],
        ),
        pending_scenario(
            "E014",
            "Residential plot requirement",
            "extraction",
            "Looking for a residential plot.",
            fields(requirement="residential plot"),
            ["budget", "currency", "location", "timeline_days"],
            ["budget", "currency"],
        ),
        pending_scenario(
            "E015",
            "Whitefield location",
            "extraction",
            "Whitefield is my preferred location.",
            fields(location="Whitefield"),
            ["requirement", "budget", "currency", "timeline_days"],
            ["requirement", "budget"],
        ),
        pending_scenario(
            "E016",
            "Sarjapur location",
            "extraction",
            "I prefer Sarjapur.",
            fields(location="Sarjapur"),
            ["requirement", "budget", "currency", "timeline_days"],
            ["requirement", "budget"],
        ),
        pending_scenario(
            "E017",
            "Timeline in days",
            "extraction",
            "I want to purchase within 45 days.",
            fields(timeline_days=45),
            ["requirement", "budget", "currency", "location"],
            ["requirement", "budget"],
        ),
        pending_scenario(
            "E018",
            "Timeline in weeks",
            "extraction",
            "I plan to buy within three weeks.",
            fields(timeline_days=21),
            ["requirement", "budget", "currency", "location"],
            ["requirement", "budget"],
        ),
        pending_scenario(
            "E019",
            "Rupee budget",
            "extraction",
            "My budget is ₹75 lakhs.",
            fields(budget="7500000", currency="INR"),
            ["requirement", "location", "timeline_days"],
            ["requirement", "location"],
        ),
        pending_scenario(
            "E020",
            "US dollar budget",
            "extraction",
            "My budget is USD 100,000.",
            fields(budget="100000", currency="USD"),
            ["requirement", "location", "timeline_days"],
            ["requirement", "location"],
        ),
        pending_scenario(
            "E021",
            "Villa and location",
            "extraction",
            "I want a villa in Whitefield.",
            fields(requirement="villa", location="Whitefield"),
            ["budget", "currency", "timeline_days"],
            ["budget", "currency"],
        ),
        pending_scenario(
            "E022",
            "Requirement and budget",
            "extraction",
            "I have ₹90 lakhs and want a 3 BHK apartment.",
            fields(requirement="3 BHK apartment", budget="9000000", currency="INR"),
            ["location", "timeline_days"],
            ["location", "timeline_days"],
        ),
        pending_scenario(
            "E023",
            "Location and timeline",
            "extraction",
            "I prefer Sarjapur and want to buy within 30 days.",
            fields(location="Sarjapur", timeline_days=30),
            ["requirement", "budget", "currency"],
            ["requirement", "budget"],
        ),
        pending_scenario(
            "E024",
            "Customer greeting",
            "extraction",
            "Hello, good morning.",
            fields(),
            ["requirement", "budget", "currency", "location", "timeline_days"],
            ["requirement", "budget"],
        ),
    ]


def build_normalization_scenarios() -> list[dict[str, object]]:
    cases = [
        ("E025", "₹50 lakh", "5000000", "INR"),
        ("E026", "₹72.5 lakhs", "7250000", "INR"),
        ("E027", "₹2 crore", "20000000", "INR"),
        ("E028", "₹0.75 crore", "7500000", "INR"),
        ("E029", "INR 8,500,000", "8500000", "INR"),
        ("E030", "Rs. 85,00,000", "8500000", "INR"),
        ("E031", "INR 6.5 million", "6500000", "INR"),
        ("E032", "85 lakhs", "8500000", None),
        ("E033", "1.5 crore", "15000000", None),
    ]
    scenarios = []
    for scenario_id, amount, budget, currency in cases:
        if currency is None:
            missing_fields = ["requirement", "currency", "location", "timeline_days"]
            fields_to_ask = ["requirement", "currency"]
        else:
            missing_fields = ["requirement", "location", "timeline_days"]
            fields_to_ask = ["requirement", "location"]

        scenarios.append(
            pending_scenario(
                scenario_id,
                f"Normalize {amount}",
                "normalization",
                f"My budget is {amount}.",
                fields(budget=budget, currency=currency),
                missing_fields,
                fields_to_ask,
            )
        )
    return scenarios


def build_qualification_scenarios() -> list[dict[str, object]]:
    cases: list[tuple[str, str, str, str, str, int, str, list[str]]] = [
        (
            "E034",
            "₹49,99,999",
            "4999999",
            "INR",
            "Whitefield",
            60,
            "unqualified",
            ["budget_below_minimum"],
        ),
        ("E035", "₹50,00,001", "5000001", "INR", "Whitefield", 60, "qualified", []),
        ("E036", "₹85 lakhs", "8500000", "INR", "Whitefield", 89, "qualified", []),
        (
            "E037",
            "₹85 lakhs",
            "8500000",
            "INR",
            "Whitefield",
            91,
            "unqualified",
            ["timeline_exceeds_limit"],
        ),
        (
            "E038",
            "USD 100,000",
            "100000",
            "USD",
            "Whitefield",
            60,
            "unqualified",
            ["currency_mismatch"],
        ),
        (
            "E039",
            "₹30 lakhs",
            "3000000",
            "INR",
            "Hebbal",
            120,
            "unqualified",
            ["budget_below_minimum", "unsupported_location", "timeline_exceeds_limit"],
        ),
        ("E040", "₹85 lakhs", "8500000", "INR", "Sarjapur", 90, "qualified", []),
    ]
    scenarios = []
    for scenario_id, amount, budget, currency, location, days, status, reasons in cases:
        lead = fields(
            requirement="3 BHK apartment",
            budget=budget,
            currency=currency,
            location=location,
            timeline_days=days,
        )
        scenarios.append(
            scenario(
                scenario_id,
                f"Qualification boundary {scenario_id}",
                "qualification",
                "Evaluate a complete lead against the business rules.",
                [
                    turn(
                        1,
                        f"I want a 3 BHK apartment in {location} for {amount} "
                        f"within {days} days.",
                        lead,
                        lead,
                        status,
                        [],
                        reasons,
                        [],
                    )
                ],
            )
        )
    return scenarios
