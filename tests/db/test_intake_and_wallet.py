from collections.abc import Callable
from datetime import UTC, date, datetime

import pytest

from coupon_wallet.domain import (
    CouponNotFoundError,
    CouponStatus,
    InvalidCouponStateError,
    User,
)
from coupon_wallet.domain.extraction import (
    CouponExtractor,
    ExtractedCoupon,
    ExtractionError,
    ImageInput,
)
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.services import CouponIntakeService, FixedClock, WalletService

CLOCK = FixedClock(datetime(2026, 12, 12, 8, 0, tzinfo=UTC))


class FakeExtractor(CouponExtractor):
    """Stands in for Claude: returns whatever the test sets, and records the call."""

    def __init__(self, result: ExtractedCoupon) -> None:
        self.result = result
        self.calls: list[dict[str, object]] = []

    async def extract(
        self, *, text: str | None, image: ImageInput | None, today: date
    ) -> ExtractedCoupon:
        self.calls.append({"text": text, "image": image, "today": today})
        return self.result


def extracted(**overrides: object) -> ExtractedCoupon:
    fields: dict[str, object] = {
        "is_coupon": True,
        "store": "קסטרו",
        "title": "50 ש״ח הנחה",
        "code": "CASTRO50",
        "value_kind": "amount",
        "value_number": 50,
        "currency": "ILS",
        "expires_on": "2026-12-31",
        "conditions": None,
        "confidence": "high",
    }
    fields.update(overrides)
    return ExtractedCoupon.model_validate(fields)


@pytest.fixture
def owner(uow_factory: Callable[[], UnitOfWork]) -> User:
    user = User(telegram_id=42, display_name="Yuval")
    with uow_factory() as uow:
        uow.users.add(user)
        uow.commit()
    return user


@pytest.fixture
def other(uow_factory: Callable[[], UnitOfWork]) -> User:
    user = User(telegram_id=43, display_name="Other")
    with uow_factory() as uow:
        uow.users.add(user)
        uow.commit()
    return user


async def test_read_does_not_save_until_confirmed(
    uow_factory: Callable[[], UnitOfWork], owner: User
) -> None:
    extractor = FakeExtractor(extracted())
    intake = CouponIntakeService(uow_factory, extractor, CLOCK)
    wallet = WalletService(uow_factory, CLOCK)

    result = await intake.read(owner, text="קוד CASTRO50")
    assert result.coupon.store == "קסטרו"
    assert extractor.calls[0]["today"] == date(2026, 12, 12)  # in the user's time zone
    assert wallet.list_active(owner) == []

    intake.save(owner, result.coupon)
    assert [c.code for c in wallet.list_active(owner)] == ["CASTRO50"]


async def test_read_flags_duplicates_and_expired(
    uow_factory: Callable[[], UnitOfWork], owner: User
) -> None:
    intake = CouponIntakeService(uow_factory, FakeExtractor(extracted()), CLOCK)
    first = await intake.read(owner, text="x")
    intake.save(owner, first.coupon)

    second = await intake.read(owner, text="x")
    assert second.duplicate_of is not None

    old = CouponIntakeService(
        uow_factory, FakeExtractor(extracted(expires_on="2026-01-01", code="OLD")), CLOCK
    )
    assert (await old.read(owner, text="x")).already_expired


async def test_read_rejects_non_coupons(uow_factory: Callable[[], UnitOfWork], owner: User) -> None:
    intake = CouponIntakeService(uow_factory, FakeExtractor(extracted(is_coupon=False)), CLOCK)
    with pytest.raises(ExtractionError):
        await intake.read(owner, text="מה נשמע?")


async def test_cannot_save_draft_for_someone_else(
    uow_factory: Callable[[], UnitOfWork], owner: User, other: User
) -> None:
    intake = CouponIntakeService(uow_factory, FakeExtractor(extracted()), CLOCK)
    result = await intake.read(owner, text="x")
    with pytest.raises(PermissionError):
        intake.save(other, result.coupon)


async def test_mark_used_and_delete(uow_factory: Callable[[], UnitOfWork], owner: User) -> None:
    intake = CouponIntakeService(uow_factory, FakeExtractor(extracted()), CLOCK)
    wallet = WalletService(uow_factory, CLOCK)
    coupon = (await intake.read(owner, text="x")).coupon
    intake.save(owner, coupon)

    assert wallet.mark_used(owner, coupon.id).status is CouponStatus.USED
    with pytest.raises(InvalidCouponStateError):
        wallet.mark_used(owner, coupon.id)
    assert wallet.list_active(owner) == []

    assert wallet.delete(owner, coupon.id).status is CouponStatus.DELETED


async def test_wallet_never_touches_other_users_coupons(
    uow_factory: Callable[[], UnitOfWork], owner: User, other: User
) -> None:
    intake = CouponIntakeService(uow_factory, FakeExtractor(extracted()), CLOCK)
    wallet = WalletService(uow_factory, CLOCK)
    coupon = (await intake.read(owner, text="x")).coupon
    intake.save(owner, coupon)

    assert wallet.list_active(other) == []
    for action in (wallet.get, wallet.mark_used, wallet.delete):
        with pytest.raises(CouponNotFoundError):
            action(other, coupon.id)
    assert wallet.get(owner, coupon.id).is_active


async def test_list_moves_past_date_coupons_to_expired(
    uow_factory: Callable[[], UnitOfWork], owner: User
) -> None:
    intake = CouponIntakeService(
        uow_factory, FakeExtractor(extracted(expires_on="2026-12-01")), CLOCK
    )
    wallet = WalletService(uow_factory, CLOCK)
    coupon = (await intake.read(owner, text="x")).coupon
    intake.save(owner, coupon)

    assert wallet.list_active(owner) == []
    assert wallet.get(owner, coupon.id).status is CouponStatus.EXPIRED
