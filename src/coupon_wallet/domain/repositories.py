"""Abstract repository interfaces.

Services depend on these, not on SQLAlchemy. The database version lives in
``coupon_wallet.infrastructure.db``; tests or a future storage can supply another.
Every coupon method takes ``owner_id`` so one user can never reach another user's data.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self
from uuid import UUID

from coupon_wallet.domain.coupon import Coupon
from coupon_wallet.domain.invite import Invite
from coupon_wallet.domain.user import User


class UserRepository(ABC):
    @abstractmethod
    def add(self, user: User) -> None: ...

    @abstractmethod
    def get(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    def get_by_telegram_id(self, telegram_id: int) -> User | None: ...


class CouponRepository(ABC):
    @abstractmethod
    def add(self, coupon: Coupon) -> None: ...

    @abstractmethod
    def get(self, owner_id: UUID, coupon_id: UUID) -> Coupon | None:
        """Return the coupon only if it belongs to ``owner_id``."""

    @abstractmethod
    def list_active(self, owner_id: UUID) -> list[Coupon]:
        """Active coupons of one owner, soonest expiry first, undated last."""

    @abstractmethod
    def find_duplicate(self, owner_id: UUID, store: str, code: str) -> Coupon | None:
        """An active coupon of this owner with the same store and code, if any."""

    @abstractmethod
    def update(self, coupon: Coupon) -> None:
        """Save changes. Raises CouponNotFoundError if the coupon is not the owner's."""


class InviteRepository(ABC):
    @abstractmethod
    def add(self, invite: Invite) -> None: ...

    @abstractmethod
    def get_by_code(self, code: str) -> Invite | None: ...

    @abstractmethod
    def update(self, invite: Invite) -> None: ...


class UnitOfWork(ABC):
    """One business operation: the repositories it uses plus a single commit.

    Use it as ``with uow_factory() as uow: ...; uow.commit()``. Leaving the block
    without calling ``commit`` rolls everything back, so a half-finished change is never saved.
    """

    users: UserRepository
    coupons: CouponRepository
    invites: InviteRepository

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
