"""Application settings, read from environment variables (never from code)."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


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
    # Comma-separated Telegram user ids, e.g. "123456789" or "123,456".
    admin_telegram_ids: Annotated[list[int], NoDecode] = []

    # Public https address of the deployed app. Render sets RENDER_EXTERNAL_URL automatically;
    # when it is known, the app registers its Telegram webhook on startup.
    public_base_url: str | None = Field(
        default=None, validation_alias=AliasChoices("PUBLIC_BASE_URL", "RENDER_EXTERNAL_URL")
    )

    # Coupon extraction with Claude.
    llm_model: str = "claude-opus-5-5"
    llm_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    extractions_per_hour: int = 30

    @field_validator("admin_telegram_ids", mode="before")
    @classmethod
    def _split_ids(cls, value: object) -> object:
        if isinstance(value, str):
            return [
                int(part)
                for part in value.replace("[", "").replace("]", "").split(",")
                if part.strip()
            ]
        return value

    @field_validator("database_url", mode="before")
    @classmethod
    def _use_psycopg_driver(cls, value: object) -> object:
        """Accept the URL exactly as Neon shows it (postgresql://...) and use psycopg."""
        if isinstance(value, str):
            for prefix in ("postgresql://", "postgres://"):
                if value.startswith(prefix):
                    return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
