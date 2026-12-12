from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from coupon_wallet.domain import Coupon, CouponStatus, InvalidCouponStateError

TODAY = date(2026, 12, 12)


def make_coupon(**kwargs: object) -> Coupon:
    return Coupon(owner_id=uuid4(), store="שופרסל", **kwargs)  # type: ignore[arg-type]


def test_new_coupon_is_active() -> None:
    coupon = make_coupon()
    assert coupon.status is CouponStatus.ACTIVE
    assert coupon.is_active


def test_store_is_required_and_trimmed() -> None:
    assert make_coupon().store == "שופרסל"
    assert Coupon(owner_id=uuid4(), store="  IKEA ").store == "IKEA"
    with pytest.raises(ValueError, match="store"):
        Coupon(owner_id=uuid4(), store="   ")


def test_days_left_and_expiry() -> None:
    coupon = make_coupon(expires_on=date(2026, 12, 19))
    assert coupon.days_left(TODAY) == 7
    assert not coupon.is_expired(TODAY)
    assert not coupon.is_expired(date(2026, 12, 19))  # still valid on the expiry day
    assert coupon.is_expired(date(2026, 12, 20))


def test_coupon_without_expiry_never_expires() -> None:
    coupon = make_coupon()
    assert coupon.days_left(TODAY) is None
    assert not coupon.is_expired(date(2099, 1, 1))


def test_mark_used_records_time() -> None:
    coupon = make_coupon()
    now = datetime(2026, 12, 12, 10, 0, tzinfo=UTC)
    coupon.mark_used(now)
    assert coupon.status is CouponStatus.USED
    assert coupon.used_at == now


def test_cannot_use_twice() -> None:
    coupon = make_coupon()
    coupon.mark_used()
    with pytest.raises(InvalidCouponStateError):
        coupon.mark_used()


def test_cannot_use_expired_coupon() -> None:
    coupon = make_coupon(expires_on=date(2026, 12, 1))
    assert coupon.expire(TODAY) is True
    assert coupon.status is CouponStatus.EXPIRED
    with pytest.raises(InvalidCouponStateError):
        coupon.mark_used()


def test_expire_does_nothing_before_expiry_date() -> None:
    coupon = make_coupon(expires_on=date(2026, 12, 31))
    assert coupon.expire(TODAY) is False
    assert coupon.is_active


def test_delete_twice_is_an_error() -> None:
    coupon = make_coupon()
    coupon.delete()
    assert coupon.status is CouponStatus.DELETED
    with pytest.raises(InvalidCouponStateError):
        coupon.delete()
