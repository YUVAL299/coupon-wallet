from typing import Any

from fastapi.testclient import TestClient

from coupon_wallet.config import Settings
from coupon_wallet.web.app import WEBHOOK_PATH, create_app


class StubTelegramApp:
    """Records updates instead of running real bot handlers."""

    bot: Any = None

    def __init__(self) -> None:
        self.updates: list[Any] = []

    async def __aenter__(self) -> "StubTelegramApp":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def start(self) -> None: ...

    async def stop(self) -> None: ...

    async def process_update(self, update: Any) -> None:
        self.updates.append(update)


def make_client() -> tuple[TestClient, StubTelegramApp]:
    stub = StubTelegramApp()
    settings = Settings(environment="test", telegram_webhook_secret="s3cret")  # noqa: S106
    return TestClient(create_app(settings, telegram_app=stub)), stub


def test_webhook_rejects_missing_or_wrong_secret() -> None:
    client, stub = make_client()
    with client:
        assert client.post(WEBHOOK_PATH, json={"update_id": 1}).status_code == 403
        wrong = {"X-Telegram-Bot-Api-Secret-Token": "nope"}
        assert client.post(WEBHOOK_PATH, json={"update_id": 1}, headers=wrong).status_code == 403
    assert stub.updates == []


def test_webhook_accepts_telegram_update() -> None:
    client, stub = make_client()
    with client:
        headers = {"X-Telegram-Bot-Api-Secret-Token": "s3cret"}
        response = client.post(WEBHOOK_PATH, json={"update_id": 7}, headers=headers)
    assert response.status_code == 200
    assert stub.updates[0].update_id == 7


def test_no_webhook_route_without_bot() -> None:
    client = TestClient(create_app(Settings(environment="test")))
    assert client.post(WEBHOOK_PATH, json={}).status_code == 404
