"""Alembic environment: connects to the database and runs migrations."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from coupon_wallet.config import get_settings
from coupon_wallet.infrastructure.db.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    # Tests pass the URL directly; everything else reads DATABASE_URL.
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    secret = get_settings().database_url
    if secret is None:
        raise RuntimeError("DATABASE_URL is not set")
    return secret.get_secret_value()


def run_migrations_offline() -> None:
    context.configure(url=_database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
