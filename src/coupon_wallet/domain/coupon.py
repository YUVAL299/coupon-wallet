"""Coupon: the central entity. It holds its data and guards its own rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from coupon_wallet.domain.errors import InvalidCouponStateError
from coupon_wallet.domain.value import CouponValue


class CouponStatus(StrEnum):
    ACTIVE = "active"
    USED = "used"
    EXPIRED = "expired"
    DELETED = "deleted"


@dataclass(slots=True)
class Coupon:
    """A single coupon owned by exactly one user.

    State changes go through methods (``mark_used``, ``expire``, ``delete``)
    so the rules live in one place instead of being repeated across the bot and web app.
    """

    owner_id: UUID
    store: str
    code: str | None = None
    title: str | None = None
    value: CouponValue | None = None
    expires_on: date | None = None
    conditions: str | None = None
    image_file_id: str | None = None
    status: CouponStatus = CouponStatus.ACTIVE
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    used_at: datetime | None = None

    def __post_init__(self) -> None:
        self.store = self.store.strip()
        if not self.store:
            raise ValueError("store is required")

    # --- queries -------------------------------------------------------------

    @property
    def is_active(self) -> bool:
        return self.status is CouponStatus.ACTIVE

    def is_expired(self, today: date) -> bool:
        """True if the expiry date has passed. A coupon is still valid on its expiry day."""
        return self.expires_on is not None and today > self.expires_on

    def days_left(self, today: date) -> int | None:
        """Days until expiry (0 = expires today, negative = already expired), or None."""
        if self.expires_on is None:
            return None
        return (self.expires_on - today).days

    # --- state changes -------------------------------------------------------

    def mark_used(self, now: datetime | None = None) -> None:
        self._require_active("mark as used")
        self.status = CouponStatus.USED
        self.used_at = now or datetime.now(UTC)

    def expire(self, today: date) -> bool:
        """Flip an active, past-date coupon to EXPIRED. Returns True if it changed."""
        if self.is_active and self.is_expired(today):
            self.status = CouponStatus.EXPIRED
            return True
        return False

    def delete(self) -> None:
        if self.status is CouponStatus.DELETED:
            raise InvalidCouponStateError("coupon is already deleted")
        self.status = CouponStatus.DELETED

    def _require_active(self, action: str) -> None:
        if not self.is_active:
            raise InvalidCouponStateError(f"cannot {action} a coupon that is {self.status.value}")
