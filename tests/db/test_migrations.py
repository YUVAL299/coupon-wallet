from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine

from coupon_wallet.infrastructure.db import Base
from tests.db.conftest import alembic_config


def test_migrations_match_models(engine: Engine) -> None:
    """Fails if a model changed without a new migration.

    Fix it with: alembic revision --autogenerate -m "describe the change"
    """
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == []


def test_downgrade_and_upgrade_again(engine: Engine, database_url: str) -> None:
    config = alembic_config(database_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
