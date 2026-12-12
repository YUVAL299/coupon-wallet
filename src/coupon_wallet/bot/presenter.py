"""Formats coupons as Hebrew Telegram messages (HTML parse mode).

Every value that came from a user or the LLM is HTML-escaped, so a coupon text
like "<b>" can never change the message's formatting or inject links.
"""

from __future__ import annotations

from datetime import date
from html import escape

from coupon_wallet.bot import texts
from coupon_wallet.domain import Coupon

# Unicode isolates keep codes, prices and English names in the right order inside RTL text.
_FSI, _PDI = "⁨", "⁩"


def _iso(value: str) -> str:
    return f"{_FSI}{value}{_PDI}"


def format_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def countdown(coupon: Coupon, today: date) -> str:
    days = coupon.days_left(today)
    if days is None:
        return texts.NO_EXPIRY
    if days < 0:
        return texts.EXPIRED_AGO
    if days == 0:
        return texts.EXPIRES_TODAY
    if days == 1:
        return texts.EXPIRES_TOMORROW
    return texts.EXPIRES_IN_DAYS.format(days=days)


def coupon_card(coupon: Coupon, today: date) -> str:
    lines = [f"<b>{escape(coupon.store)}</b>"]
    if coupon.title:
        lines.append(escape(coupon.title))
    if coupon.value:
        lines.append(f"{texts.FIELD_VALUE}: {_iso(escape(str(coupon.value)))}")
    if coupon.code:
        lines.append(f"{texts.FIELD_CODE}: <code>{escape(coupon.code)}</code>")
    if coupon.expires_on:
        lines.append(
            f"{texts.FIELD_EXPIRES}: {_iso(format_date(coupon.expires_on))}"
            f" ({countdown(coupon, today)})"
        )
    else:
        lines.append(f"{texts.FIELD_EXPIRES}: {texts.NO_EXPIRY}")
    if coupon.conditions:
        lines.append(f"{texts.FIELD_CONDITIONS}: {escape(coupon.conditions)}")
    return "\n".join(lines)


def confirmation(coupon: Coupon, today: date, warnings: list[str]) -> str:
    parts = [texts.CONFIRM_TITLE, "", coupon_card(coupon, today)]
    if warnings:
        parts += ["", *warnings]
    parts += ["", texts.CONFIRM_QUESTION]
    return "\n".join(parts)
