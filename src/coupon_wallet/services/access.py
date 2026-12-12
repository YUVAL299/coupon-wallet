"""Who may use the bot: admins, and people who redeemed an invite code."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from coupon_wallet.domain import InvalidInviteError, Invite, NotAllowedError, User
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.services.clock import Clock


class AccessService:
    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        admin_telegram_ids: Iterable[int],
        clock: Clock | None = None,
    ) -> None:
        self._uow = uow_factory
        self._admins = frozenset(admin_telegram_ids)
        self._clock = clock or Clock()

    def is_admin(self, user: User) -> bool:
        return user.telegram_id in self._admins

    def identify(self, telegram_id: int) -> User | None:
        with self._uow() as uow:
            return uow.users.get_by_telegram_id(telegram_id)

    def register(self, telegram_id: int, display_name: str, invite_code: str | None) -> User:
        """Return the existing user, or create one if they are an admin or bring a valid invite.

        Raises InvalidInviteError when a new person has no valid code.
        """
        with self._uow() as uow:
            existing = uow.users.get_by_telegram_id(telegram_id)
            if existing is not None:
                return existing

            user = User(telegram_id=telegram_id, display_name=display_name[:200] or "משתמש")
            if telegram_id in self._admins:
                uow.users.add(user)
                uow.commit()
                return user

            invite = uow.invites.get_by_code(invite_code) if invite_code else None
            if invite is None:
                raise InvalidInviteError("missing or unknown invite code")
            uow.users.add(user)
            invite.redeem(user.id, self._clock.now())  # raises if used or expired
            uow.invites.update(invite)
            uow.commit()
            return user

    def create_invite(self, admin: User) -> Invite:
        if not self.is_admin(admin):
            raise NotAllowedError("only admins can create invites")
        with self._uow() as uow:
            invite = Invite(created_by=admin.id, created_at=self._clock.now())
            uow.invites.add(invite)
            uow.commit()
            return invite
