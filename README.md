# Smart Coupon Wallet

A Hebrew Telegram bot and web app that stores your coupons, lets you search and manage them in chat, and reminds you before they expire.

Status: milestone 3, Telegram bot with text and photo intake. See the [project definition](https://claude.ai/artifact/SCFPHNacV3NU31fmtKKTuv) for scope, architecture and roadmap.

## Stack

Python 3.12+, FastAPI, python-telegram-bot, PostgreSQL (Neon), Pydantic, pytest, ruff, mypy. Deployed as a Docker image on Render.

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
cp .env.example .env   # fill in values; never commit .env
uvicorn coupon_wallet.web.app:app --reload
```

Open http://localhost:8000/health.

## Database

PostgreSQL, accessed through SQLAlchemy 2.0. The schema is managed by Alembic migrations in `migrations/versions/`.

```bash
alembic upgrade head                                  # create or update tables (uses DATABASE_URL)
alembic revision --autogenerate -m "add tags column"  # after changing models.py
```

## Checks

The database tests need an empty PostgreSQL database. CI starts one automatically;
locally set `TEST_DATABASE_URL` (default `postgresql+psycopg://postgres@localhost:5432/coupon_wallet_test`).

```bash
ruff check . && ruff format --check .
mypy
pytest
```

## Running the bot

The bot needs `TELEGRAM_BOT_TOKEN` (from @BotFather), `DATABASE_URL`, `LLM_API_KEY` and your
Telegram user id in `ADMIN_TELEGRAM_IDS`.

```bash
alembic upgrade head
python -m coupon_wallet.bot poll                                   # local development
python -m coupon_wallet.bot set-webhook https://your-app.onrender.com  # once, after deploying
```

In production the FastAPI app receives updates at `/telegram/webhook` and checks
`TELEGRAM_WEBHOOK_SECRET` on every request.

Bot commands: `/start [invite code]`, `/list`, `/help`, `/invite` (admins only). Any other text or
photo is read as a new coupon and shown for confirmation before it is saved.

## Docker

```bash
docker build -t coupon-wallet .
docker run --rm -p 8000:8000 --env-file .env coupon-wallet
```

## Project layout

```
src/coupon_wallet/
  config.py                 settings from environment variables
  domain/                   plain Python business classes (no database code)
    coupon.py               Coupon entity and CouponStatus
    value.py                CouponValue (amount or percent)
    user.py                 User
    repositories.py         abstract repository interfaces
  infrastructure/db/        PostgreSQL implementation
    models.py               SQLAlchemy tables
    repositories.py         SqlCouponRepository, SqlUserRepository
  domain/extraction.py      ExtractedCoupon schema and the CouponExtractor interface
  domain/invite.py          single-use invite codes
  services/                 use cases: access (invites), intake, wallet
  infrastructure/llm/       ClaudeCouponExtractor (Anthropic API)
  bot/                      Telegram handlers, Hebrew texts, message formatting
  web/app.py                FastAPI app: health check and Telegram webhook
migrations/                 Alembic migrations
tests/
  domain/                   fast tests, no database
  db/                       PostgreSQL tests, including user isolation
```

## Workflow

See [CONTRIBUTING.md](CONTRIBUTING.md).
