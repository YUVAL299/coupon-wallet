FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Run as an unprivileged user.
RUN useradd --create-home --uid 10001 app

COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
RUN pip install --upgrade pip && pip install .

USER app

ENV PORT=8000
EXPOSE 8000
# Apply database migrations, then start the web server.
CMD ["sh", "-c", "alembic upgrade head && uvicorn coupon_wallet.web.app:app --host 0.0.0.0 --port ${PORT}"]
