from fastapi.testclient import TestClient

from coupon_wallet.config import Settings
from coupon_wallet.web.app import create_app


def test_health_returns_ok() -> None:
    client = TestClient(create_app(Settings(environment="test")))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_docs_hidden_in_production() -> None:
    client = TestClient(create_app(Settings(environment="production")))
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_secrets_not_leaked_in_repr() -> None:
    settings = Settings(telegram_bot_token="123:secret-token")  # noqa: S106
    assert "secret-token" not in repr(settings)
