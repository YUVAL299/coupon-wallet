"""Invite: a single-use code that lets one new person join while the bot is invite-only."""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from coupon_wallet.domain.errors import InvalidInviteError

INVITE_LIFETIME = timedelta(days=7)
# No 0/O or 1/I/L, so codes are easy to read aloud and type.
_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def _new_code() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(8))


@dataclass(slots=True)
class Invite:
    created_by: UUID
    code: str = field(default_factory=_new_code)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    used_by: UUID | None = None
    used_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.expires_at is None:
            self.expires_at = self.created_at + INVITE_LIFETIME

    def is_usable(self, now: datetime) -> bool:
        return self.used_by is None and self.expires_at is not None and now < self.expires_at

    def redeem(self, user_id: UUID, now: datetime) -> None:
        if not self.is_usable(now):
            raise InvalidInviteError("invite is used or expired")
        self.used_by = user_id
        self.used_at = now
