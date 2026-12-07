"""Prometheus metrics, served at /metrics (slice 6, K33).

Three numbers answer "is it working?": how many requests, how fast, and
whether the Redis cache is helping. Prometheus scrapes /metrics and keeps
the history; this module only counts.
"""

import os
import time

from flask import g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
    multiprocess,
)

# Labels split one metric into series. Keep their values few: every new
# value is a new series that Prometheus stores. That's why the label is the
# route ("/<code>"), never the path ("/aB3dE6fG"): one series, not millions.
REQUESTS = Counter(
    "kancilink_http_requests_total",
    "HTTP requests answered, by method, route and status code.",
    ["method", "route", "status"],
)
LATENCY = Histogram(
    "kancilink_http_request_duration_seconds",
    "Seconds from the start of a request to its response, by method and route.",
    ["method", "route"],
)
CACHE_LOOKUPS = Counter(
    "kancilink_cache_lookups_total",
    "Redis lookups for a short code, by result: hit, miss or error.",
    ["result"],
)
# Create all three series now, at 0, so they exist before the first lookup.
# A series that appears later has no "before" to compare with.
for result in ("hit", "miss", "error"):
    CACHE_LOOKUPS.labels(result=result)


def init_app(app):
    """Time and count every request the app answers."""
    app.before_request(start_timer)
    app.after_request(record)


def start_timer():
    # g lives for one request; perf_counter is a clock made for durations.
    g.metrics_start = time.perf_counter()


def record(response):
    # No rule matched (a 404 for an unknown path, or a 405): one shared label.
    route = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(request.method, route, response.status_code).inc()
    start = g.pop("metrics_start", None)
    if start is not None:
        LATENCY.labels(request.method, route).observe(time.perf_counter() - start)
    return response


def render():
    """The body and content type of /metrics."""
    # gunicorn runs several worker processes, and each one counts only the
    # requests it handled. With PROMETHEUS_MULTIPROC_DIR set, each worker
    # writes its numbers to files there, and this adds them all up. Without
    # it (tests, flask run), there's one process and the default registry.
    if "PROMETHEUS_MULTIPROC_DIR" in os.environ:
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
    else:
        registry = REGISTRY
    return generate_latest(registry), CONTENT_TYPE_LATEST
