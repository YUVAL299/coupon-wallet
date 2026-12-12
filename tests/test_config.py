import pytest

from coupon_wallet.config import Settings


def test_neon_url_gets_psycopg_driver() -> None:
    s = Settings(database_url="postgresql://u:p@ep-x.neon.tech/db?sslmode=require")
    assert s.database_url is not None
    assert s.database_url.get_secret_value().startswith("postgresql+psycopg://u:p@ep-x")


def test_explicit_driver_is_kept() -> None:
    s = Settings(database_url="postgresql+psycopg://u@h/db")
    assert s.database_url is not None
    assert s.database_url.get_secret_value() == "postgresql+psycopg://u@h/db"


@pytest.mark.parametrize("raw", ["123", "123,456", "[123, 456]", " 123 , 456 "])
def test_admin_ids_accept_plain_text(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", raw)
    assert Settings().admin_telegram_ids[0] == 123


def test_render_url_is_picked_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://coupon-wallet.onrender.com")
    assert Settings().public_base_url == "https://coupon-wallet.onrender.com"
