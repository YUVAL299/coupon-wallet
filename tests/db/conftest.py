"""Fixtures for tests that need a real PostgreSQL database.

Set TEST_DATABASE_URL to point at an empty database. The schema is built by
running the real Alembic migrations, so the migrations are tested too.
Each test runs inside a transaction that is rolled back, so tests never see
each other's data.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from coupon_wallet.domain import User
from coupon_wallet.domain.repositories import UnitOfWork
from coupon_wallet.infrastructure.db import SqlCouponRepository, SqlUnitOfWork, SqlUserRepository

DEFAULT_URL = "postgresql+psycopg://postgres@localhost:5432/coupon_wallet_test"
ROOT = Path(__file__).resolve().parents[2]


def alembic_config(url: str) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


@pytest.fixture(scope="session")
def database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_URL)


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(alembic_config(database_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def users(session: Session) -> SqlUserRepository:
    return SqlUserRepository(session)


@pytest.fixture
def coupons(session: Session) -> SqlCouponRepository:
    return SqlCouponRepository(session)


@pytest.fixture
def alice(users: SqlUserRepository) -> User:
    user = User(telegram_id=111, display_name="Alice")
    users.add(user)
    return user


@pytest.fixture
def bob(users: SqlUserRepository) -> User:
    user = User(telegram_id=222, display_name="Bob")
    users.add(user)
    return user


@pytest.fixture
def uow_factory(engine: Engine) -> Iterator[Callable[[], UnitOfWork]]:
    """A UnitOfWork factory whose commits stay inside one outer transaction, rolled back after."""
    connection = engine.connect()
    transaction = connection.begin()

    def factory() -> UnitOfWork:
        return SqlUnitOfWork(Session(bind=connection, join_transaction_mode="create_savepoint"))

    yield factory
    transaction.rollback()
    connection.close()
