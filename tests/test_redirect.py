import pytest

from app import cache as cache_module
from app import links


# --- Checking the code's shape (no database needed) ---


@pytest.mark.parametrize("code", ["aB3xK9qZ", "00000000", "ZZZZZZZZ"])
def test_accepts_codes_we_could_have_made(code):
    assert links.is_valid_code(code)


@pytest.mark.parametrize(
    "code",
    [
        "",
        "aB3xK9q",  # 7 characters
        "aB3xK9qZZ",  # 9 characters
        "aB3x-9qZ",  # not in the alphabet
        "aB3xK9q.",
        "ÄB3xK9qZ",  # not ASCII
    ],
)
def test_rejects_codes_we_never_make(code):
    assert not links.is_valid_code(code)


def test_impossible_code_is_404_without_touching_postgres_or_redis(client_offline):
    # Both are unreachable here: if the app tried either, this would error.
    response = client_offline.get("/not-a-code")

    assert response.status_code == 404
    assert "error" in response.get_json()


# --- GET /<code> ---


def test_redirects_to_the_target(client, db):
    link = links.create_link(db, "https://example.com/page?q=1")

    response = client.get(f"/{link.code}")

    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/page?q=1"


def test_unknown_code_is_404(client, db):
    response = client.get("/aB3xK9qZ")

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_health_is_not_treated_as_a_code(client):
    assert client.get("/health").status_code == 200


# --- The Redis cache ---


def test_first_visit_fills_the_cache(client, db, cache):
    link = links.create_link(db, "https://example.com")
    assert cache.get(f"link:{link.code}") is None  # creating doesn't cache

    client.get(f"/{link.code}")

    assert cache.get(f"link:{link.code}") == "https://example.com"
    assert 0 < cache.ttl(f"link:{link.code}") <= cache_module.TTL_SECONDS


def test_cached_link_is_served_from_redis(client, db, cache):
    # This code is in Redis but not in Postgres: a redirect proves Redis was
    # asked first and Postgres was skipped.
    cache.set("link:onlyInRd", "https://from-redis.example")

    response = client.get("/onlyInRd")

    assert response.status_code == 302
    assert response.headers["Location"] == "https://from-redis.example"


def test_unknown_code_is_not_cached(client, db, cache):
    client.get("/aB3xK9qZ")

    assert cache.get("link:aB3xK9qZ") is None


# --- When Redis is down ---


def test_redis_down_falls_back_to_postgres(client_redis_down, db, caplog):
    link = links.create_link(db, "https://example.com")

    response = client_redis_down.get(f"/{link.code}")

    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com"
    # Both the read and the write to Redis failed, and each was logged.
    assert "Redis read failed" in caplog.text
    assert "Redis write failed" in caplog.text


def test_redis_down_unknown_code_is_still_404(client_redis_down, db):
    assert client_redis_down.get("/aB3xK9qZ").status_code == 404
