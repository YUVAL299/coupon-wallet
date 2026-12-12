# Smart Coupon Wallet

A Hebrew Telegram bot and web app that stores your coupons, lets you search and manage them in chat, and reminds you before they expire.

Status: milestone 1, project skeleton. See the [project definition](https://claude.ai/artifact/SCFPHNacV3NU31fmtKKTuv) for scope, architecture and roadmap.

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

## Checks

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
  config.py      settings from environment variables
  web/app.py     FastAPI app factory
tests/           pytest suite
```

## Workflow

See [CONTRIBUTING.md](CONTRIBUTING.md).
