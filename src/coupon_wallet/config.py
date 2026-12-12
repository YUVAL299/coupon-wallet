"""Application settings, read from environment variables (never from code)."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration in one validated object.

    Secrets use ``SecretStr`` so they are never printed in logs or reprs.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    default_timezone: str = "Asia/Jerusalem"

    # Filled in by later milestones; optional here so the skeleton runs without them.
    telegram_bot_token: SecretStr | None = None
    telegram_webhook_secret: SecretStr | None = None
    database_url: SecretStr | None = None
    llm_api_key: SecretStr | None = None
    jobs_secret: SecretStr | None = None
    admin_telegram_ids: list[int] = []

    # Coupon extraction with Claude.
    llm_model: str = "claude-opus-5-5"
    llm_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    extractions_per_hour: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
