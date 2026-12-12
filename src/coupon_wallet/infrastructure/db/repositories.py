"""PostgreSQL implementations of the repository interfaces.

Each repository works inside a Session it is given. The caller (a service)
decides when to commit, so several changes can be saved together or not at all.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from coupon_wallet.domain.coupon import Coupon, CouponStatus
from coupon_wallet.domain.errors import CouponNotFoundError
from coupon_wallet.domain.repositories import CouponRepository, UserRepository
from coupon_wallet.domain.user import User
from coupon_wallet.domain.value import CouponValue, ValueKind
from coupon_wallet.infrastructure.db.models import CouponRow, UserRow

# --- mapping between rows and domain objects ---------------------------------


def _user_from_row(row: UserRow) -> User:
    return User(
        id=row.id,
        telegram_id=row.telegram_id,
        display_name=row.display_name,
        timezone=row.timezone,
        created_at=row.created_at,
    )


def _coupon_from_row(row: CouponRow) -> Coupon:
    value = None
    if row.value_kind is not None and row.value_number is not None:
        value = CouponValue(ValueKind(row.value_kind), row.value_number, row.value_currency)
    return Coupon(
        id=row.id,
        owner_id=row.owner_id,
        store=row.store,
        code=row.code,
        title=row.title,
        value=value,
        expires_on=row.expires_on,
        conditions=row.conditions,
        image_file_id=row.image_file_id,
        status=CouponStatus(row.status),
        created_at=row.created_at,
        used_at=row.used_at,
    )


def _coupon_columns(coupon: Coupon) -> dict[str, object]:
    """Columns a coupon may change after creation. id, owner_id and created_at never change."""
    value = coupon.value
    return {
        "store": coupon.store,
        "code": coupon.code,
        "title": coupon.title,
        "value_kind": value.kind.value if value else None,
        "value_number": value.number if value else None,
        "value_currency": value.currency if value else None,
        "expires_on": coupon.expires_on,
        "conditions": coupon.conditions,
        "image_file_id": coupon.image_file_id,
        "status": coupon.status.value,
        "used_at": coupon.used_at,
    }


# --- repositories ------------------------------------------------------------


class SqlUserRepository(UserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> None:
        self._session.add(
            UserRow(
                id=user.id,
                telegram_id=user.telegram_id,
                display_name=user.display_name,
                timezone=user.timezone,
                created_at=user.created_at,
            )
        )
        self._session.flush()

    def get(self, user_id: UUID) -> User | None:
        row = self._session.get(UserRow, user_id)
        return _user_from_row(row) if row else None

    def get_by_telegram_id(self, telegram_id: int) -> User | None:
        row = self._session.scalar(select(UserRow).where(UserRow.telegram_id == telegram_id))
        return _user_from_row(row) if row else None


class SqlCouponRepository(CouponRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, coupon: Coupon) -> None:
        self._session.add(
            CouponRow(
                id=coupon.id,
                owner_id=coupon.owner_id,
                created_at=coupon.created_at,
                **_coupon_columns(coupon),
            )
        )
        self._session.flush()

    def get(self, owner_id: UUID, coupon_id: UUID) -> Coupon | None:
        row = self._session.scalar(
            select(CouponRow).where(CouponRow.id == coupon_id, CouponRow.owner_id == owner_id)
        )
        return _coupon_from_row(row) if row else None

    def list_active(self, owner_id: UUID) -> list[Coupon]:
        rows = self._session.scalars(
            select(CouponRow)
            .where(CouponRow.owner_id == owner_id, CouponRow.status == CouponStatus.ACTIVE.value)
            .order_by(CouponRow.expires_on.asc().nulls_last(), CouponRow.created_at)
        )
        return [_coupon_from_row(r) for r in rows]

    def find_duplicate(self, owner_id: UUID, store: str, code: str) -> Coupon | None:
        row = self._session.scalar(
            select(CouponRow)
            .where(
                CouponRow.owner_id == owner_id,
                CouponRow.status == CouponStatus.ACTIVE.value,
                CouponRow.code == code,
                CouponRow.store.ilike(store.strip()),
            )
            .limit(1)
        )
        return _coupon_from_row(row) if row else None

    def update(self, coupon: Coupon) -> None:
        # Filtering by owner_id as well as id means a coupon object that was
        # tampered with cannot overwrite someone else's row.
        result = self._session.execute(
            update(CouponRow)
            .where(CouponRow.id == coupon.id, CouponRow.owner_id == coupon.owner_id)
            .values(**_coupon_columns(coupon))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise CouponNotFoundError(str(coupon.id))
