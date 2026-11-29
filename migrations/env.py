"""Alembic runs this file on every command (upgrade, downgrade, revision...).

Trimmed from the `alembic init` template: only "online" mode, which runs
migrations against a live database. (Offline mode, which prints SQL
instead, was removed: nothing here uses it.)
"""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.models import Base

config = context.config

if config.config_file_name is not None:
    # disable_existing_loggers=False: don't silence loggers that are
    # already set up (pytest's, when the tests run migrations).
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# The tables Alembic compares the database against, for --autogenerate.
target_metadata = Base.metadata


def database_url():
    # The tests pass their database in config.attributes; everything else
    # (you, compose, the deploy) uses the DATABASE_URL environment variable.
    url = config.attributes.get("database_url") or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    return url


# NullPool: open one connection, close it when done. A migration is a
# one-off job, so there's no point keeping a pool of connections.
engine = create_engine(database_url(), poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
