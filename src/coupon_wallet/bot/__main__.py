"""Command-line entry points for the bot.

python -m coupon_wallet.bot poll                 run locally with long polling
python -m coupon_wallet.bot set-webhook <url>    point Telegram at the deployed app
"""

from __future__ import annotations

import asyncio
import logging
import sys

from coupon_wallet.bot.app import build_telegram_app
from coupon_wallet.config import get_settings

WEBHOOK_PATH = "/telegram/webhook"


async def _set_webhook(base_url: str) -> None:
    settings = get_settings()
    if settings.telegram_webhook_secret is None:
        raise SystemExit("TELEGRAM_WEBHOOK_SECRET is not set")
    app = build_telegram_app(settings, webhook=True)
    async with app:
        await app.bot.set_webhook(
            url=base_url.rstrip("/") + WEBHOOK_PATH,
            secret_token=settings.telegram_webhook_secret.get_secret_value(),
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True,
        )
    print("Webhook set.")


def main(argv: list[str]) -> None:
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # its logs include the bot token
    if argv[:1] == ["poll"]:
        build_telegram_app(get_settings(), webhook=False).run_polling(
            allowed_updates=["message", "callback_query"]
        )
    elif argv[:1] == ["set-webhook"] and len(argv) == 2:
        asyncio.run(_set_webhook(argv[1]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
