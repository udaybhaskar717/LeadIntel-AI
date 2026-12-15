from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings(monkeypatch) -> None:

    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("DEBUG", raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "LeadIntel AI"
    assert settings.environment == "development"
    assert settings.debug is False


def test_environment_override(monkeypatch) -> None:

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DEBUG", "false")

    settings = Settings(_env_file=None)

    assert settings.environment == "production"
    assert settings.debug is False


def test_default_business_settings(monkeypatch) -> None:
    for name in (
        "BUSINESS_ID",
        "MINIMUM_BUDGET",
        "BUSINESS_CURRENCY",
        "SUPPORTED_LOCATIONS",
        "MAXIMUM_TIMELINE_DAYS",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.business_id == UUID("00000000-0000-4000-8000-000000000001")
    assert settings.minimum_budget == Decimal("5000000")
    assert settings.business_currency == "INR"
    assert settings.supported_locations == ["Whitefield", "Sarjapur"]
    assert settings.maximum_timeline_days == 90


def test_business_settings_environment_override(monkeypatch) -> None:
    monkeypatch.setenv("BUSINESS_ID", "11111111-1111-4111-8111-111111111111")
    monkeypatch.setenv("MINIMUM_BUDGET", "7500000.50")
    monkeypatch.setenv("BUSINESS_CURRENCY", "USD")
    monkeypatch.setenv("SUPPORTED_LOCATIONS", '["Boston", "Seattle"]')
    monkeypatch.setenv("MAXIMUM_TIMELINE_DAYS", "45")

    settings = Settings(_env_file=None)

    assert settings.business_id == UUID("11111111-1111-4111-8111-111111111111")
    assert settings.minimum_budget == Decimal("7500000.50")
    assert settings.business_currency == "USD"
    assert settings.supported_locations == ["Boston", "Seattle"]
    assert settings.maximum_timeline_days == 45


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("BUSINESS_ID", "invalid"),
        ("MINIMUM_BUDGET", "-1"),
        ("BUSINESS_CURRENCY", "inr"),
        ("MAXIMUM_TIMELINE_DAYS", "-1"),
    ],
)
def test_invalid_business_settings_are_rejected(monkeypatch, name, value) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
