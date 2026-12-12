"""FastAPI application factory. Bot webhook and dashboard routes are added in later milestones."""

from fastapi import FastAPI

from coupon_wallet import __version__
from coupon_wallet.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    is_prod = settings.environment == "production"
    app = FastAPI(
        title="Smart Coupon Wallet",
        version=__version__,
        # Do not expose interactive API docs in production.
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/openapi.json",
    )

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
