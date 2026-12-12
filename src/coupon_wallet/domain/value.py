"""CouponValue: what a coupon is worth. An immutable value object."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from coupon_wallet.domain.errors import InvalidCouponValueError


class ValueKind(StrEnum):
    AMOUNT = "amount"  # a fixed sum, e.g. 50 ILS off
    PERCENT = "percent"  # a percentage, e.g. 20% off


@dataclass(frozen=True, slots=True)
class CouponValue:
    """Either a fixed amount in a currency, or a percentage.

    Build it with ``CouponValue.amount(...)`` or ``CouponValue.percent(...)``;
    the constructor checks that the combination of fields makes sense.
    """

    kind: ValueKind
    number: Decimal
    currency: str | None = None

    def __post_init__(self) -> None:
        if self.number <= 0:
            raise InvalidCouponValueError("value must be positive")
        if self.kind is ValueKind.AMOUNT:
            if self.currency is None or len(self.currency) != 3 or not self.currency.isupper():
                raise InvalidCouponValueError("amount needs a 3-letter currency code like ILS")
        else:
            if self.currency is not None:
                raise InvalidCouponValueError("percent value must not have a currency")
            if self.number > 100:
                raise InvalidCouponValueError("percent cannot exceed 100")

    @classmethod
    def amount(cls, number: Decimal | int | str, currency: str = "ILS") -> CouponValue:
        return cls(ValueKind.AMOUNT, Decimal(number), currency.upper())

    @classmethod
    def percent(cls, number: Decimal | int | str) -> CouponValue:
        return cls(ValueKind.PERCENT, Decimal(number))

    def __str__(self) -> str:
        if self.kind is ValueKind.PERCENT:
            return f"{_plain(self.number)}%"
        symbol = "₪" if self.currency == "ILS" else f"{self.currency} "
        return f"{symbol}{_plain(self.number)}"


def _plain(number: Decimal) -> str:
    """50.00 -> '50', 12.50 -> '12.5' (never scientific notation like 5E+1)."""
    return format(number.normalize(), "f")
