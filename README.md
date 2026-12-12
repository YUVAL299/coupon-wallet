# Smart Coupon Wallet

A Hebrew Telegram bot and web app that stores your coupons, lets you search and manage them in chat, and reminds you before they expire.

Status: milestone 2, domain model and database. See the [project definition](https://claude.ai/artifact/SCFPHNacV3NU31fmtKKTuv) for scope, architecture and roadmap.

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
  web/app.py                FastAPI app factory
migrations/                 Alembic migrations
tests/
  domain/                   fast tests, no database
  db/                       PostgreSQL tests, including user isolation
```

## Workflow

See [CONTRIBUTING.md](CONTRIBUTING.md).
