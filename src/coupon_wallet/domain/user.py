"""User: one person using the wallet, identified by their Telegram account."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

DEFAULT_TIMEZONE = "Asia/Jerusalem"


@dataclass(slots=True)
class User:
    telegram_id: int
    display_name: str
    timezone: str = DEFAULT_TIMEZONE
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
