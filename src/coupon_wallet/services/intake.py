"""Adding coupons: read a message or photo, let the user confirm, then save."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from coupon_wallet.domain import Coupon, User
from coupon_wallet.domain.extraction import CouponExtractor, ImageInput, to_coupon
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.services.clock import Clock


@dataclass(frozen=True, slots=True)
class IntakeResult:
    """A coupon that is ready to save, plus anything the user should know first."""

    coupon: Coupon
    low_confidence: bool
    duplicate_of: Coupon | None
    already_expired: bool


class CouponIntakeService:
    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        extractor: CouponExtractor,
        clock: Clock | None = None,
    ) -> None:
        self._uow = uow_factory
        self._extractor = extractor
        self._clock = clock or Clock()

    async def read(
        self,
        owner: User,
        *,
        text: str | None,
        image: ImageInput | None = None,
        image_file_id: str | None = None,
    ) -> IntakeResult:
        """Extract a coupon. Nothing is saved yet. Raises ExtractionError if it is not a coupon."""
        today = self._today(owner)
        extracted = await self._extractor.extract(text=text, image=image, today=today)
        coupon = to_coupon(extracted, owner_id=owner.id, today=today, image_file_id=image_file_id)

        duplicate = None
        if coupon.code:
            with self._uow() as uow:
                duplicate = uow.coupons.find_duplicate(owner.id, coupon.store, coupon.code)

        return IntakeResult(
            coupon=coupon,
            low_confidence=extracted.confidence == "low",
            duplicate_of=duplicate,
            already_expired=coupon.is_expired(today),
        )

    def save(self, owner: User, coupon: Coupon) -> None:
        if coupon.owner_id != owner.id:
            raise PermissionError("coupon belongs to another user")
        with self._uow() as uow:
            uow.coupons.add(coupon)
            uow.commit()

    def _today(self, owner: User) -> date:
        return self._clock.today_in(owner.timezone)
