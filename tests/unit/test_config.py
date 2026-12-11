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
