from decimal import Decimal
from functools import lru_cache
from typing import Literal
from uuid import UUID

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LeadIntel AI"
    app_version: str = "0.1.0"

    environment: Literal["development", "testing", "staging", "production"] = (
        "development"
    )

    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"

    business_id: UUID = UUID("00000000-0000-4000-8000-000000000001")
    minimum_budget: Decimal = Field(default=Decimal("5000000"), ge=0)
    business_currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    supported_locations: list[str] = Field(
        default_factory=lambda: ["Whitefield", "Sarjapur"]
    )
    maximum_timeline_days: int = Field(default=90, ge=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
