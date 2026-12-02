import pytest

from app.auth import has_valid_token

TOKEN = "a" * 32


# --- Reading the Authorization header (no app needed) ---


@pytest.mark.parametrize("header", [f"Bearer {TOKEN}", f"bearer {TOKEN}", f"BEARER {TOKEN}"])
def test_accepts_the_right_token(header):
    assert has_valid_token(header, TOKEN)


@pytest.mark.parametrize(
    "header",
    [
        None,  # no header at all
        "",
        TOKEN,  # token without "Bearer "
        "Bearer",
        "Bearer ",
        f"Basic {TOKEN}",  # another scheme
        f"Bearer {TOKEN[:-1]}",  # one character short
        f"Bearer {TOKEN}a",  # one character too many
        f"Bearer  {TOKEN}",  # two spaces
        "Bearer " + "é" * 32,  # not ASCII: must not crash
    ],
)
def test_rejects_everything_else(header):
    assert not has_valid_token(header, TOKEN)


# --- POST /links ---


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
def test_post_without_the_right_token_is_401(client_offline, headers):
    # client_offline has no reachable Postgres: a 401 here also proves the
    # token is checked before anything is saved.
    response = client_offline.post("/links", json={"url": "https://example.com"}, headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "error" in response.get_json()


def test_bad_body_without_token_is_401_not_400(client_offline):
    # The token comes first: strangers don't learn which URLs we'd accept.
    response = client_offline.post("/links", json={"url": "ftp://example.com"})

    assert response.status_code == 401


def test_post_with_the_right_token_creates_the_link(client, db, auth):
    response = client.post("/links", json={"url": "https://example.com"}, headers=auth)

    assert response.status_code == 201


def test_redirect_needs_no_token(client, db, auth):
    code = client.post("/links", json={"url": "https://example.com"}, headers=auth).get_json()["code"]

    assert client.get(f"/{code}").status_code == 302


# --- robots.txt ---


def test_robots_txt_asks_crawlers_to_stay_out(client_offline):
    response = client_offline.get("/robots.txt")

    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    assert response.get_data(as_text=True) == "User-agent: *\nDisallow: /\n"
