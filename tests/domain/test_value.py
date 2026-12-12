from decimal import Decimal

import pytest

from coupon_wallet.domain import CouponValue, InvalidCouponValueError, ValueKind


def test_amount_defaults_to_shekels() -> None:
    value = CouponValue.amount(50)
    assert value.kind is ValueKind.AMOUNT
    assert value.number == Decimal(50)
    assert value.currency == "ILS"
    assert str(value) == "₪50"


def test_percent_has_no_currency() -> None:
    value = CouponValue.percent("20")
    assert value.currency is None
    assert str(value) == "20%"


@pytest.mark.parametrize(
    "build",
    [
        lambda: CouponValue.amount(0),
        lambda: CouponValue.amount(-5),
        lambda: CouponValue.amount(10, "shekel"),
        lambda: CouponValue.percent(0),
        lambda: CouponValue.percent(150),
        lambda: CouponValue(ValueKind.PERCENT, Decimal(10), "ILS"),
    ],
)
def test_invalid_values_are_rejected(build: object) -> None:
    with pytest.raises(InvalidCouponValueError):
        build()  # type: ignore[operator]


def test_values_are_immutable() -> None:
    value = CouponValue.amount(50)
    with pytest.raises(AttributeError):
        value.number = Decimal(1)  # type: ignore[misc]
