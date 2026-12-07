from prometheus_client import REGISTRY

from app import links

# The counters live for the whole test run, not one test, so every test
# reads a value before and after, and checks the difference.


def value(name, **labels):
    """A metric's current value; 0 if that series doesn't exist yet."""
    return REGISTRY.get_sample_value(name, labels) or 0


def requests_count(method, route, status):
    return value("kancilink_http_requests_total", method=method, route=route, status=status)


def cache_count(result):
    return value("kancilink_cache_lookups_total", result=result)


# --- GET /metrics ---


def test_metrics_is_prometheus_text(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.content_type.startswith("text/plain")
    body = response.get_data(as_text=True)
    assert "# TYPE kancilink_http_requests_total counter" in body
    assert "# TYPE kancilink_http_request_duration_seconds histogram" in body
    assert "# TYPE kancilink_cache_lookups_total counter" in body


def test_metrics_works_with_postgres_and_redis_down(client_offline):
    # Prometheus must still see the app when its databases are gone.
    assert client_offline.get("/metrics").status_code == 200


# --- Counting requests ---


def test_counts_a_request_by_route_and_status(client):
    before = requests_count("GET", "/health", "200")

    client.get("/health")

    assert requests_count("GET", "/health", "200") == before + 1


def test_times_a_request(client):
    before = value("kancilink_http_request_duration_seconds_count", method="GET", route="/health")

    client.get("/health")

    after = value("kancilink_http_request_duration_seconds_count", method="GET", route="/health")
    assert after == before + 1


def test_labels_a_redirect_by_route_not_by_code(client_offline):
    # /<code>, not /aB3xK9qZ: one series for every code (see app/metrics.py).
    before = requests_count("GET", "/<code>", "404")

    client_offline.get("/not-a-code")

    assert requests_count("GET", "/<code>", "404") == before + 1


def test_unmatched_paths_share_one_label(client):
    # POST /health matches no rule that allows POST: a 405 with no route.
    before = requests_count("POST", "unmatched", "405")

    client.post("/health")

    assert requests_count("POST", "unmatched", "405") == before + 1


def test_counts_a_500(client_offline, auth):
    # In tests, Flask re-raises errors so we see them. On the server it turns
    # them into a 500 and still runs the after_request hooks: copy that here.
    client_offline.application.config["PROPAGATE_EXCEPTIONS"] = False
    before = requests_count("POST", "/links", "500")

    response = client_offline.post("/links", json={"url": "https://example.com"}, headers=auth)

    assert response.status_code == 500
    assert requests_count("POST", "/links", "500") == before + 1


# --- Counting cache lookups ---


def test_cache_series_exist_from_the_start(client):
    body = client.get("/metrics").get_data(as_text=True)

    for result in ("hit", "miss", "error"):
        assert f'kancilink_cache_lookups_total{{result="{result}"}}' in body


def test_counts_a_miss_then_a_hit(client, db, cache):
    link = links.create_link(db, "https://example.com")
    misses, hits = cache_count("miss"), cache_count("hit")

    client.get(f"/{link.code}")  # not cached yet: Postgres, then cached
    client.get(f"/{link.code}")  # from Redis

    assert cache_count("miss") == misses + 1
    assert cache_count("hit") == hits + 1


def test_counts_an_error_when_redis_is_down(client_redis_down, db):
    link = links.create_link(db, "https://example.com")
    errors = cache_count("error")

    response = client_redis_down.get(f"/{link.code}")

    assert response.status_code == 302  # Postgres still answered
    assert cache_count("error") == errors + 1
