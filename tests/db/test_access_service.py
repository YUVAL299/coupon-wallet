from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest

from coupon_wallet.domain import InvalidInviteError, NotAllowedError
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.services import AccessService, FixedClock

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=UTC)
ADMIN_ID = 1000


@pytest.fixture
def access(uow_factory: Callable[[], UnitOfWork]) -> AccessService:
    return AccessService(uow_factory, admin_telegram_ids=[ADMIN_ID], clock=FixedClock(NOW))


def test_admin_can_register_without_invite(access: AccessService) -> None:
    user = access.register(ADMIN_ID, "Yuval", None)
    assert access.identify(ADMIN_ID) == user
    assert access.is_admin(user)


def test_stranger_cannot_register_without_invite(access: AccessService) -> None:
    with pytest.raises(InvalidInviteError):
        access.register(555, "Stranger", None)
    assert access.identify(555) is None


def test_stranger_cannot_register_with_made_up_code(access: AccessService) -> None:
    with pytest.raises(InvalidInviteError):
        access.register(555, "Stranger", "AAAAAAAA")


def test_invite_lets_exactly_one_person_join(access: AccessService) -> None:
    admin = access.register(ADMIN_ID, "Yuval", None)
    invite = access.create_invite(admin)

    friend = access.register(2000, "Friend", invite.code.lower())  # codes are case-insensitive
    assert access.identify(2000) == friend

    with pytest.raises(InvalidInviteError):
        access.register(3000, "Second friend", invite.code)
    assert access.identify(3000) is None


def test_registering_again_returns_same_user(access: AccessService) -> None:
    first = access.register(ADMIN_ID, "Yuval", None)
    assert access.register(ADMIN_ID, "Yuval", None) == first


def test_expired_invite_is_rejected(uow_factory: Callable[[], UnitOfWork]) -> None:
    access = AccessService(uow_factory, [ADMIN_ID], clock=FixedClock(NOW))
    admin = access.register(ADMIN_ID, "Yuval", None)
    invite = access.create_invite(admin)

    later = AccessService(uow_factory, [ADMIN_ID], clock=FixedClock(NOW + timedelta(days=8)))
    with pytest.raises(InvalidInviteError):
        later.register(2000, "Late friend", invite.code)


def test_only_admins_create_invites(access: AccessService) -> None:
    admin = access.register(ADMIN_ID, "Yuval", None)
    friend = access.register(2000, "Friend", access.create_invite(admin).code)
    with pytest.raises(NotAllowedError):
        access.create_invite(friend)
