import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app import create_app

# Database tests need a real, throwaway Postgres database, for example:
#   export TEST_DATABASE_URL=postgresql+psycopg:///kancilink_test
# Every test run WIPES it, so never point this at real data.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
# Tests that don't touch the database still need a URL to build the app.
# Nothing ever connects to it: the engine only connects on the first query.
# Port 1 on this machine: if a test does hit it by mistake, it fails at once.
UNUSED_DATABASE_URL = "postgresql+psycopg://127.0.0.1:1/unused"

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


@pytest.fixture
def app():
    app = create_app(database_url=TEST_DATABASE_URL or UNUSED_DATABASE_URL)
    app.config["TESTING"] = True
    yield app
    # Close this app's pooled connections, so test runs don't pile them up.
    app.extensions["db_engine"].dispose()


@pytest.fixture
def client(app):
    """A fake browser for tests: it calls the app without starting a server."""
    return app.test_client()


@pytest.fixture(scope="session")
def alembic_config():
    """Runs once per test run: rebuild the schema with the real migrations."""
    if not TEST_DATABASE_URL:
        pytest.skip("set TEST_DATABASE_URL to run the database tests")
    config = Config(ALEMBIC_INI)
    config.attributes["database_url"] = TEST_DATABASE_URL
    # Down to nothing, then up to the latest: both directions get exercised.
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return config


@pytest.fixture
def db(alembic_config, app):
    """An empty links table. Returns the app's Session, to look at rows."""
    with app.extensions["db_engine"].begin() as connection:
        connection.execute(text("TRUNCATE links RESTART IDENTITY"))
    return app.extensions["db_session"]
