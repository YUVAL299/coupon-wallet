from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from coupon_wallet.domain import CouponValue
from coupon_wallet.domain.extraction import ExtractedCoupon, ExtractionError, ImageInput, to_coupon

TODAY = date(2026, 12, 12)


def extracted(**overrides: object) -> ExtractedCoupon:
    fields: dict[str, object] = {
        "is_coupon": True,
        "store": "  שופרסל ",
        "title": None,
        "code": "SHU-100",
        "value_kind": "amount",
        "value_number": 100,
        "currency": "ils",
        "expires_on": "2026-12-31",
        "conditions": None,
        "confidence": "high",
    }
    fields.update(overrides)
    return ExtractedCoupon.model_validate(fields)


def test_builds_a_clean_coupon() -> None:
    coupon = to_coupon(extracted(), owner_id=uuid4(), today=TODAY, image_file_id="F1")
    assert coupon.store == "שופרסל"
    assert coupon.value == CouponValue.amount(100, "ILS")
    assert coupon.expires_on == date(2026, 12, 31)
    assert coupon.image_file_id == "F1"


def test_non_coupon_is_rejected() -> None:
    with pytest.raises(ExtractionError):
        to_coupon(extracted(is_coupon=False), owner_id=uuid4(), today=TODAY)


def test_missing_store_is_rejected() -> None:
    with pytest.raises(ExtractionError):
        to_coupon(extracted(store="  "), owner_id=uuid4(), today=TODAY)


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"value_kind": "percent", "value_number": 150, "currency": None}, None),
        ({"value_number": -10}, None),
        ({"value_kind": "percent", "value_number": 20, "currency": None}, CouponValue.percent(20)),
        ({"value_number": 12.5}, CouponValue(CouponValue.amount(1).kind, Decimal("12.50"), "ILS")),
    ],
)
def test_invalid_values_are_dropped_not_trusted(
    overrides: dict[str, object], expected: CouponValue | None
) -> None:
    coupon = to_coupon(extracted(**overrides), owner_id=uuid4(), today=TODAY)
    assert coupon.value == expected


def test_bad_date_becomes_no_date() -> None:
    coupon = to_coupon(extracted(expires_on="31/12/2026"), owner_id=uuid4(), today=TODAY)
    assert coupon.expires_on is None


def test_long_fields_are_trimmed() -> None:
    coupon = to_coupon(extracted(title="א" * 5000), owner_id=uuid4(), today=TODAY)
    assert coupon.title is not None and len(coupon.title) == 500


def test_image_input_checks_type_and_size() -> None:
    with pytest.raises(ExtractionError):
        ImageInput(data=b"x", media_type="image/gif")  # type: ignore[arg-type]
    with pytest.raises(ExtractionError):
        ImageInput(data=b"x" * (5 * 1024 * 1024 + 1), media_type="image/jpeg")
    assert ImageInput(data=b"x", media_type="image/png").media_type == "image/png"
