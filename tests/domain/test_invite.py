from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from coupon_wallet.domain import InvalidInviteError, Invite

NOW = datetime(2026, 12, 12, tzinfo=UTC)


def test_code_is_eight_readable_characters() -> None:
    code = Invite(created_by=uuid4()).code
    assert len(code) == 8
    assert not set(code) & set("01OIL")


def test_redeem_once() -> None:
    invite = Invite(created_by=uuid4(), created_at=NOW)
    invite.redeem(uuid4(), NOW)
    assert not invite.is_usable(NOW)
    with pytest.raises(InvalidInviteError):
        invite.redeem(uuid4(), NOW)


def test_expires_after_a_week() -> None:
    invite = Invite(created_by=uuid4(), created_at=NOW)
    assert invite.is_usable(NOW + timedelta(days=6))
    assert not invite.is_usable(NOW + timedelta(days=7))
