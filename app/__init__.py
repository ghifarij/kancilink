import os

from flask import Flask, redirect, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import cache, metrics
from app.auth import check_token_setting, has_valid_token
from app.links import create_link, find_target, is_valid_code, is_valid_target


def create_app(database_url=None, redis_url=None, api_token=None):
    """Build and return the Flask app.

    The app is built inside a function so that each test can make its own
    fresh copy, and pass in its own database, Redis and API token.
    """
    if database_url is None:
        database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        # Fail at startup with a clear message, not on the first request.
        raise RuntimeError("DATABASE_URL is not set")
    if redis_url is None:
        redis_url = os.environ.get("REDIS_URL")
    if not redis_url:
        # A missing setting is a config mistake, so refuse to start (K28).
        # Redis being down while the app runs is fine: see app/cache.py.
        raise RuntimeError("REDIS_URL is not set")
    if api_token is None:
        api_token = os.environ.get("API_TOKEN")
    check_token_setting(api_token)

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
    redis_client = cache.connect(redis_url)
    app.extensions["redis"] = redis_client
    metrics.init_app(app)

    @app.get("/health")
    def health():
        # Flask turns a dict into a JSON response with status 200.
        return {"status": "ok"}

    @app.get("/metrics")
    def metrics_page():
        # For Prometheus, inside the Docker network. Not for the internet:
        # nginx must not pass /metrics on (tutorial 13).
        body, content_type = metrics.render()
        return body, {"Content-Type": content_type}

    @app.get("/robots.txt")
    def robots_txt():
        # Asks every search engine to crawl nothing, so short links don't
        # show up in search results (K8, K31). Polite bots obey; it's not a lock.
        return "User-agent: *\nDisallow: /\n", {"Content-Type": "text/plain"}

    @app.post("/links")
    def post_link():
        # The token is checked first: a stranger learns nothing, not even
        # whether their URL would have been accepted.
        if not has_valid_token(request.headers.get("Authorization"), api_token):
            # 401 = "who are you?". WWW-Authenticate says how to log in (K29).
            return {"error": "missing or wrong API token"}, 401, {"WWW-Authenticate": "Bearer"}

        body = request.get_json(silent=True)  # None if the body isn't JSON
        url = body.get("url") if isinstance(body, dict) else None
        if not is_valid_target(url):
            return {"error": "url must be an http or https URL, at most 2048 characters"}, 400

        link = create_link(Session, url)
        return {"code": link.code, "url": link.target_url}, 201

    # Flask tries fixed paths like /health before this pattern, but only a
    # rule that also allows the method wins: GET /links lands here (a 404),
    # because /links only allows POST.
    @app.get("/<code>")
    def follow_link(code):
        # A code that can't exist never reaches Redis or Postgres.
        target_url = find_target(Session, redis_client, code) if is_valid_code(code) else None
        if target_url is None:
            return {"error": "no link with that code"}, 404
        # 302, not 301: browsers cache a 301 forever and stop asking us (K25).
        return redirect(target_url, code=302)

    return app
