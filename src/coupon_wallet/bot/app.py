"""Builds the python-telegram-bot Application with all services wired in.

This is the "composition root": the one place that picks concrete classes
(PostgreSQL, Claude) for the interfaces the rest of the code depends on.
"""

from __future__ import annotations

from typing import Any

import anthropic
from telegram.ext import Application, ApplicationBuilder

from coupon_wallet.bot.handlers import CouponBot
from coupon_wallet.config import Settings
from coupon_wallet.infrastructure.db import make_engine, make_session_factory, sql_uow_factory
from coupon_wallet.infrastructure.llm import ClaudeCouponExtractor
from coupon_wallet.services import (
    AccessService,
    Clock,
    CouponIntakeService,
    RateLimiter,
    WalletService,
)

TelegramApp = Application[Any, Any, Any, Any, Any, Any]

WEBHOOK_PATH = "/telegram/webhook"


def build_coupon_bot(settings: Settings) -> CouponBot:
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is not set")
    if settings.llm_api_key is None:
        raise RuntimeError("LLM_API_KEY is not set")

    engine = make_engine(settings.database_url.get_secret_value())
    uow_factory = sql_uow_factory(make_session_factory(engine))
    clock = Clock()
    extractor = ClaudeCouponExtractor(
        anthropic.AsyncAnthropic(api_key=settings.llm_api_key.get_secret_value()),
        model=settings.llm_model,
        effort=settings.llm_effort,
    )
    return CouponBot(
        access=AccessService(uow_factory, settings.admin_telegram_ids, clock),
        intake=CouponIntakeService(uow_factory, extractor, clock),
        wallet=WalletService(uow_factory, clock),
        limiter=RateLimiter(settings.extractions_per_hour, per_seconds=3600),
        clock=clock,
    )


def build_telegram_app(settings: Settings, *, webhook: bool) -> TelegramApp:
    """``webhook=True`` for production (updates arrive through FastAPI), False for polling."""
    if settings.telegram_bot_token is None:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    builder = ApplicationBuilder().token(settings.telegram_bot_token.get_secret_value())
    if webhook:
        builder = builder.updater(None)
    app = builder.build()
    build_coupon_bot(settings).register(app)
    return app


async def register_webhook(app: TelegramApp, base_url: str, secret: str) -> None:
    """Tell Telegram where to send updates. Safe to call on every startup."""
    await app.bot.set_webhook(
        url=base_url.rstrip("/") + WEBHOOK_PATH,
        secret_token=secret,
        allowed_updates=["message", "callback_query"],
    )
