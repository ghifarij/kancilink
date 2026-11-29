import os

from flask import Flask, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.links import create_link, is_valid_target


def create_app(database_url=None):
    """Build and return the Flask app.

    The app is built inside a function so that each test can make its own
    fresh copy, and pass in its own database.
    """
    if database_url is None:
        database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        # Fail at startup with a clear message, not on the first request.
        raise RuntimeError("DATABASE_URL is not set")

    app = Flask(__name__)

    # The engine holds a pool of connections; it connects lazily, on the
    # first query. pool_pre_ping checks a connection before using it, so a
    # Postgres restart doesn't leave the app holding dead connections.
    engine = create_engine(database_url, pool_pre_ping=True)
    # Session() opens one unit of work. expire_on_commit=False keeps a saved
    # object's fields readable after its session has closed.
    Session = sessionmaker(engine, expire_on_commit=False)
    app.extensions["db_engine"] = engine
    app.extensions["db_session"] = Session

    @app.get("/health")
    def health():
        # Flask turns a dict into a JSON response with status 200.
        return {"status": "ok"}

    @app.post("/links")
    def post_link():
        body = request.get_json(silent=True)  # None if the body isn't JSON
        url = body.get("url") if isinstance(body, dict) else None
        if not is_valid_target(url):
            return {"error": "url must be an http or https URL, at most 2048 characters"}, 400

        link = create_link(Session, url)
        return {"code": link.code, "url": link.target_url}, 201

    return app
