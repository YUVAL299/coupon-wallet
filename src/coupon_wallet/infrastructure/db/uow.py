"""SQLAlchemy implementation of the UnitOfWork: one session, one transaction."""

from __future__ import annotations

from collections.abc import Callable
from types import TracebackType

from sqlalchemy.orm import Session, sessionmaker

from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.infrastructure.db.repositories import (
    SqlCouponRepository,
    SqlInviteRepository,
    SqlUserRepository,
)


class SqlUnitOfWork(UnitOfWork):
    def __init__(self, session: Session) -> None:
        self._session = session
        self.users = SqlUserRepository(session)
        self.coupons = SqlCouponRepository(session)
        self.invites = SqlInviteRepository(session)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        super().__exit__(exc_type, exc, tb)
        self._session.close()

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()


def sql_uow_factory(sessions: sessionmaker[Session]) -> Callable[[], UnitOfWork]:
    return lambda: SqlUnitOfWork(sessions())
