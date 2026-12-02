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

# Cache tests need a real Redis database that the tests may wipe, e.g.
#   export TEST_REDIS_URL=redis://127.0.0.1:6379/1
# The /1 is the database number: keep tests off /0, where the dev app is.
TEST_REDIS_URL = os.environ.get("TEST_REDIS_URL")
# Port 1 again: a Redis that is always down. Without TEST_REDIS_URL, every
# test runs with Redis down, which the app must survive anyway.
UNUSED_REDIS_URL = "redis://127.0.0.1:1/0"

# The token every test app accepts. Not a secret: it only exists in tests.
TEST_API_TOKEN = "test-token-" + "x" * 21  # 32 characters, the minimum

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


def build_app(database_url, redis_url):
    app = create_app(database_url=database_url, redis_url=redis_url, api_token=TEST_API_TOKEN)
    app.config["TESTING"] = True
    return app


def close(app):
    # Close this app's pooled connections, so test runs don't pile them up.
    app.extensions["db_engine"].dispose()
    app.extensions["redis"].close()


@pytest.fixture
def app():
    app = build_app(
        TEST_DATABASE_URL or UNUSED_DATABASE_URL,
        TEST_REDIS_URL or UNUSED_REDIS_URL,
    )
    if TEST_REDIS_URL:
        app.extensions["redis"].flushdb()  # every test starts with an empty cache
    yield app
    close(app)


@pytest.fixture
def client(app):
    """A fake browser for tests: it calls the app without starting a server."""
    return app.test_client()


@pytest.fixture
def auth():
    """Headers that carry the right API token, for POST /links."""
    return {"Authorization": f"Bearer {TEST_API_TOKEN}"}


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


@pytest.fixture
def cache(app):
    """The app's Redis client, on an empty test database."""
    if not TEST_REDIS_URL:
        pytest.skip("set TEST_REDIS_URL to run the cache tests")
    return app.extensions["redis"]


@pytest.fixture
def client_redis_down(db):
    """A client for an app on the test database whose Redis is down."""
    app = build_app(TEST_DATABASE_URL, UNUSED_REDIS_URL)
    yield app.test_client()
    close(app)


@pytest.fixture
def client_offline():
    """A client for an app whose Postgres and Redis are both unreachable."""
    app = build_app(UNUSED_DATABASE_URL, UNUSED_REDIS_URL)
    yield app.test_client()
    close(app)
