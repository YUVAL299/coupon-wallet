"""Viewing and managing saved coupons. Every method is scoped to one owner."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from coupon_wallet.domain import Coupon, CouponNotFoundError, User
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.services.clock import Clock


class WalletService:
    def __init__(self, uow_factory: Callable[[], UnitOfWork], clock: Clock | None = None) -> None:
        self._uow = uow_factory
        self._clock = clock or Clock()

    def list_active(self, owner: User) -> list[Coupon]:
        """Active coupons, soonest expiry first. Past-date ones are moved to EXPIRED on the way."""
        today = self._clock.today_in(owner.timezone)
        with self._uow() as uow:
            coupons = uow.coupons.list_active(owner.id)
            still_active = []
            for coupon in coupons:
                if coupon.expire(today):
                    uow.coupons.update(coupon)
                else:
                    still_active.append(coupon)
            uow.commit()
            return still_active

    def get(self, owner: User, coupon_id: UUID) -> Coupon:
        with self._uow() as uow:
            coupon = uow.coupons.get(owner.id, coupon_id)
        if coupon is None:
            raise CouponNotFoundError(str(coupon_id))
        return coupon

    def mark_used(self, owner: User, coupon_id: UUID) -> Coupon:
        return self._change(owner, coupon_id, lambda c: c.mark_used(self._clock.now()))

    def delete(self, owner: User, coupon_id: UUID) -> Coupon:
        return self._change(owner, coupon_id, lambda c: c.delete())

    def _change(self, owner: User, coupon_id: UUID, action: Callable[[Coupon], None]) -> Coupon:
        with self._uow() as uow:
            coupon = uow.coupons.get(owner.id, coupon_id)
            if coupon is None:
                raise CouponNotFoundError(str(coupon_id))
            action(coupon)  # the entity enforces its own rules
            uow.coupons.update(coupon)
            uow.commit()
            return coupon
