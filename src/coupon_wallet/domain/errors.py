"""Errors raised by the domain layer."""


class DomainError(Exception):
    """Base class for every rule violation in the domain."""


class InvalidCouponValueError(DomainError):
    """A coupon value is malformed, e.g. a negative amount or a percent above 100."""


class InvalidCouponStateError(DomainError):
    """An action is not allowed in the coupon's current status, e.g. using it twice."""


class CouponNotFoundError(DomainError):
    """No coupon with this id exists for this owner."""


class InvalidInviteError(DomainError):
    """An invite code is unknown, already used, or expired."""


class NotAllowedError(DomainError):
    """The user may not perform this action (e.g. a non-admin creating invites)."""
