"""Domain model: plain Python classes with no database or Telegram code."""

from coupon_wallet.domain.coupon import Coupon, CouponStatus
from coupon_wallet.domain.errors import (
    CouponNotFoundError,
    DomainError,
    InvalidCouponStateError,
    InvalidCouponValueError,
    InvalidInviteError,
    NotAllowedError,
)
from coupon_wallet.domain.invite import Invite
from coupon_wallet.domain.user import User
from coupon_wallet.domain.value import CouponValue, ValueKind

__all__ = [
    "Coupon",
    "CouponNotFoundError",
    "CouponStatus",
    "CouponValue",
    "DomainError",
    "InvalidCouponStateError",
    "InvalidCouponValueError",
    "InvalidInviteError",
    "Invite",
    "NotAllowedError",
    "User",
    "ValueKind",
]
