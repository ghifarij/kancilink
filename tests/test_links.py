import pytest
from alembic import command
from sqlalchemy import select

from app import links
from app.models import CODE_LENGTH, Link


# --- Checking the target URL (no database needed) ---


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://example.com:8080/a/b?q=1#top",
        "HTTPS://EXAMPLE.COM",
        "https://xn--r8jz45g.jp/%C3%BC",  # non-ASCII, already encoded
        "https://example.com/" + "a" * (links.MAX_URL_LENGTH - 20),  # exactly 2048
    ],
)
def test_accepts_http_and_https(url):
    assert links.is_valid_target(url)


@pytest.mark.parametrize(
    "url",
    [
        None,
        42,
        "",
        "example.com",  # no scheme
        "ftp://example.com",
        "javascript:alert(1)",
        "https://",  # no host
        "https://exa mple.com",  # space
        "https://example.com/\r\nSet-Cookie:x=1",  # line break, no space
        "https://例え.jp/ü",  # not ASCII: can't go in a header as-is
        "http://[::1",  # broken IPv6 address
        "http://example.com:abc/",  # port isn't a number
        "http://example.com:99999/",  # port out of range
        "https://example.com/" + "a" * (links.MAX_URL_LENGTH - 19),  # 2049
    ],
)
def test_rejects_everything_else(url):
    assert not links.is_valid_target(url)


def test_new_code_has_the_right_length_and_alphabet():
    code = links.new_code()

    assert len(code) == CODE_LENGTH
    assert set(code) <= set(links.ALPHABET)


# --- POST /links ---


def test_create_link_saves_it(client, db, auth):
    response = client.post("/links", json={"url": "https://example.com"}, headers=auth)

    assert response.status_code == 201
    body = response.get_json()
    assert body["url"] == "https://example.com"
    with db() as session:
        saved = session.scalars(select(Link)).one()
    assert saved.code == body["code"]
    assert saved.target_url == "https://example.com"
    assert saved.created_at is not None  # filled in by Postgres


def test_same_url_twice_gets_two_codes(client, db, auth):
    first = client.post("/links", json={"url": "https://example.com"}, headers=auth)
    second = client.post("/links", json={"url": "https://example.com"}, headers=auth)

    assert first.get_json()["code"] != second.get_json()["code"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {"url": "ftp://example.com"}},
        {"json": {}},  # no url field
        {"json": ["https://example.com"]},  # JSON, but not an object
        {"data": "not json", "content_type": "application/json"},
        {"data": "url=https://example.com"},  # a form, not JSON
    ],
)
def test_bad_requests_get_400_and_save_nothing(client, db, auth, kwargs):
    response = client.post("/links", headers=auth, **kwargs)

    assert response.status_code == 400
    assert "error" in response.get_json()
    with db() as session:
        assert session.scalars(select(Link)).all() == []


# --- What happens when a code is already taken ---


def test_clashing_code_is_retried(db, monkeypatch):
    links.create_link(db, "https://first.example")
    taken = links.create_link(db, "https://second.example").code
    # The next two codes clash with an existing row; the third is free.
    codes = iter([taken, taken, "freecode"])
    monkeypatch.setattr(links, "new_code", lambda: next(codes))

    link = links.create_link(db, "https://third.example")

    assert link.code == "freecode"
    with db() as session:
        assert len(session.scalars(select(Link)).all()) == 3


def test_gives_up_after_max_attempts(db, monkeypatch):
    taken = links.create_link(db, "https://first.example").code
    monkeypatch.setattr(links, "new_code", lambda: taken)

    with pytest.raises(RuntimeError, match="no free code"):
        links.create_link(db, "https://second.example")


# --- Migrations ---


def test_migrations_match_the_models(alembic_config):
    # Fails if app/models.py was changed without generating a migration.
    command.check(alembic_config)
