from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from coupon_wallet.domain import Coupon, CouponNotFoundError, CouponStatus, CouponValue, User
from coupon_wallet.infrastructure.db import SqlCouponRepository, SqlUserRepository


def test_user_round_trip(users: SqlUserRepository, alice: User) -> None:
    assert users.get(alice.id) == alice
    assert users.get_by_telegram_id(111) == alice
    assert users.get_by_telegram_id(999) is None


def test_telegram_id_is_unique(users: SqlUserRepository, alice: User) -> None:
    with pytest.raises(IntegrityError):
        users.add(User(telegram_id=alice.telegram_id, display_name="Copy"))


def test_coupon_round_trip_keeps_every_field(coupons: SqlCouponRepository, alice: User) -> None:
    coupon = Coupon(
        owner_id=alice.id,
        store="קסטרו",
        code="CASTRO50",
        title='50 ש"ח הנחה',
        value=CouponValue.amount(50),
        expires_on=date(2026, 12, 31),
        conditions='בקנייה מעל 200 ש"ח',
        image_file_id="AgACAgQAAxkBAAI",
    )
    coupons.add(coupon)
    loaded = coupons.get(alice.id, coupon.id)
    assert loaded == coupon


def test_percent_value_round_trip(coupons: SqlCouponRepository, alice: User) -> None:
    coupon = Coupon(owner_id=alice.id, store="IKEA", value=CouponValue.percent(15))
    coupons.add(coupon)
    loaded = coupons.get(alice.id, coupon.id)
    assert loaded is not None
    assert loaded.value == CouponValue.percent(15)


def test_list_active_sorts_by_expiry_and_skips_inactive(
    coupons: SqlCouponRepository, alice: User
) -> None:
    later = Coupon(owner_id=alice.id, store="A", expires_on=date(2027, 1, 30))
    sooner = Coupon(owner_id=alice.id, store="B", expires_on=date(2026, 12, 20))
    undated = Coupon(owner_id=alice.id, store="C")
    used = Coupon(owner_id=alice.id, store="D", expires_on=date(2026, 12, 13))
    used.mark_used()
    for c in (later, sooner, undated, used):
        coupons.add(c)

    assert [c.store for c in coupons.list_active(alice.id)] == ["B", "A", "C"]


def test_update_saves_state_changes(coupons: SqlCouponRepository, alice: User) -> None:
    coupon = Coupon(owner_id=alice.id, store="Fox")
    coupons.add(coupon)
    coupon.mark_used()
    coupons.update(coupon)
    loaded = coupons.get(alice.id, coupon.id)
    assert loaded is not None
    assert loaded.status is CouponStatus.USED
    assert loaded.used_at is not None


def test_find_duplicate_ignores_store_case(coupons: SqlCouponRepository, alice: User) -> None:
    coupons.add(Coupon(owner_id=alice.id, store="IKEA", code="X1"))
    assert coupons.find_duplicate(alice.id, "ikea", "X1") is not None
    assert coupons.find_duplicate(alice.id, "IKEA", "X2") is None


def test_database_rejects_invalid_value(session: Session, alice: User) -> None:
    """The CHECK constraint is a second line of defence behind CouponValue's own validation."""
    from sqlalchemy import text

    with pytest.raises(IntegrityError):
        session.execute(
            text(
                "INSERT INTO coupons (id, owner_id, store, status, created_at, value_kind,"
                " value_number) VALUES (:id, :owner, 'X', 'active', now(), 'percent', 150)"
            ),
            {"id": uuid4(), "owner": alice.id},
        )


# --- data isolation between users -------------------------------------------


class TestIsolation:
    """User B must never read, change or even detect user A's coupons."""

    def test_get_returns_nothing_for_another_owner(
        self, coupons: SqlCouponRepository, alice: User, bob: User
    ) -> None:
        coupon = Coupon(owner_id=alice.id, store="Zara", code="SECRET")
        coupons.add(coupon)
        assert coupons.get(bob.id, coupon.id) is None

    def test_list_active_shows_only_own_coupons(
        self, coupons: SqlCouponRepository, alice: User, bob: User
    ) -> None:
        coupons.add(Coupon(owner_id=alice.id, store="Zara"))
        coupons.add(Coupon(owner_id=bob.id, store="H&M"))
        assert [c.store for c in coupons.list_active(bob.id)] == ["H&M"]

    def test_find_duplicate_does_not_reveal_other_users_codes(
        self, coupons: SqlCouponRepository, alice: User, bob: User
    ) -> None:
        coupons.add(Coupon(owner_id=alice.id, store="Zara", code="SECRET"))
        assert coupons.find_duplicate(bob.id, "Zara", "SECRET") is None

    def test_update_cannot_take_over_another_users_coupon(
        self, coupons: SqlCouponRepository, alice: User, bob: User
    ) -> None:
        coupon = Coupon(owner_id=alice.id, store="Zara")
        coupons.add(coupon)
        forged = Coupon(id=coupon.id, owner_id=bob.id, store="Hacked")
        with pytest.raises(CouponNotFoundError):
            coupons.update(forged)
        still = coupons.get(alice.id, coupon.id)
        assert still is not None
        assert still.store == "Zara"
