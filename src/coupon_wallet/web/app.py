"""FastAPI application: health check and the Telegram webhook."""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from telegram import Update

from coupon_wallet import __version__
from coupon_wallet.config import Settings, get_settings

log = logging.getLogger(__name__)

WEBHOOK_PATH = "/telegram/webhook"  # same as coupon_wallet.bot.app.WEBHOOK_PATH


def create_app(settings: Settings | None = None, telegram_app: Any | None = None) -> FastAPI:
    """Build the web app.

    ``telegram_app`` is the bot's Application. When it is not given and a bot token is
    configured, one is built here. Tests pass a stub instead.
    """
    settings = settings or get_settings()
    is_prod = settings.environment == "production"

    if telegram_app is None and settings.telegram_bot_token is not None:
        from coupon_wallet.bot.app import build_telegram_app

        telegram_app = build_telegram_app(settings, webhook=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if telegram_app is None:
            yield
            return
        async with telegram_app:  # initialize + shutdown
            await telegram_app.start()
            if settings.public_base_url and settings.telegram_webhook_secret:
                from coupon_wallet.bot.app import register_webhook

                await register_webhook(
                    telegram_app,
                    settings.public_base_url,
                    settings.telegram_webhook_secret.get_secret_value(),
                )
                log.info("telegram webhook registered")
            yield
            await telegram_app.stop()

    app = FastAPI(
        title="Smart Coupon Wallet",
        version=__version__,
        # Do not expose interactive API docs in production.
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/openapi.json",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    if telegram_app is not None:
        secret = settings.telegram_webhook_secret
        if secret is None:
            raise RuntimeError("TELEGRAM_WEBHOOK_SECRET is required when the bot is enabled")
        expected = secret.get_secret_value()

        @app.post(WEBHOOK_PATH, include_in_schema=False)
        async def telegram_webhook(
            request: Request,
            x_telegram_bot_api_secret_token: str = Header(default=""),
        ) -> dict[str, bool]:
            # Only Telegram knows the secret, so this rejects forged updates.
            if not hmac.compare_digest(x_telegram_bot_api_secret_token, expected):
                raise HTTPException(status_code=403)
            data = await request.json()
            update = Update.de_json(data, telegram_app.bot)
            await telegram_app.process_update(update)
            return {"ok": True}

    return app


def _default_app() -> FastAPI:
    return create_app()


app = _default_app()
