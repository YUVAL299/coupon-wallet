from datetime import date
from uuid import uuid4

from coupon_wallet.bot import presenter, texts
from coupon_wallet.domain import Coupon, CouponValue

TODAY = date(2026, 12, 12)


def test_card_shows_fields_in_hebrew() -> None:
    coupon = Coupon(
        owner_id=uuid4(),
        store="קסטרו",
        code="CASTRO50",
        value=CouponValue.amount(50),
        expires_on=date(2026, 12, 19),
    )
    card = presenter.coupon_card(coupon, TODAY)
    assert "<b>קסטרו</b>" in card
    assert "<code>CASTRO50</code>" in card
    assert "₪50" in card
    assert "19/12/2026" in card
    assert "בעוד 7 ימים" in card


def test_user_text_is_escaped() -> None:
    coupon = Coupon(owner_id=uuid4(), store="<a href='x'>evil</a>", code="<b>")
    card = presenter.coupon_card(coupon, TODAY)
    assert "<a href" not in card
    assert "&lt;a href=" in card
    assert "<code>&lt;b&gt;</code>" in card


def test_countdown_words() -> None:
    def c(d: date | None) -> Coupon:
        return Coupon(owner_id=uuid4(), store="X", expires_on=d)

    assert presenter.countdown(c(None), TODAY) == texts.NO_EXPIRY
    assert presenter.countdown(c(TODAY), TODAY) == texts.EXPIRES_TODAY
    assert presenter.countdown(c(date(2026, 12, 13)), TODAY) == texts.EXPIRES_TOMORROW
    assert presenter.countdown(c(date(2026, 12, 1)), TODAY) == texts.EXPIRED_AGO


def test_confirmation_includes_warnings() -> None:
    coupon = Coupon(owner_id=uuid4(), store="X")
    text = presenter.confirmation(coupon, TODAY, [texts.WARN_DUPLICATE])
    assert texts.WARN_DUPLICATE in text
    assert text.endswith(texts.CONFIRM_QUESTION)
