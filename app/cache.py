"""The Redis cache in front of Postgres, for redirect lookups.

Redis is only a copy. If it's down, every function here logs a warning and
acts like a cache miss, so the caller falls back to Postgres (K7).
"""

import logging

import redis

from app import metrics

log = logging.getLogger(__name__)

# Links never change, so the TTL only stops Redis from growing forever:
# a link nobody visits for a day drops out (K27).
TTL_SECONDS = 24 * 60 * 60
# How long to wait for Redis before giving up. With the 5-second default, a
# hung Redis would add up to 10 seconds to a redirect: 5 for the read and
# 5 for the write. A refused connection fails at once either way.
TIMEOUT_SECONDS = 0.2


def connect(redis_url):
    """A Redis client. Like the SQLAlchemy engine, it connects lazily."""
    return redis.Redis.from_url(
        redis_url,
        socket_connect_timeout=TIMEOUT_SECONDS,
        socket_timeout=TIMEOUT_SECONDS,
        decode_responses=True,  # give back str, not bytes
    )


def key(code):
    # A prefix keeps link keys apart from anything else stored in Redis later.
    return f"link:{code}"


def get_target(client, code):
    """The cached target URL, or None on a miss or when Redis is down."""
    try:
        target_url = client.get(key(code))
    except redis.RedisError as error:
        log.warning("Redis read failed, using Postgres: %s", error)
        metrics.CACHE_LOOKUPS.labels(result="error").inc()
        return None
    metrics.CACHE_LOOKUPS.labels(result="hit" if target_url is not None else "miss").inc()
    return target_url


def save_target(client, code, target_url):
    """Cache a link. If Redis is down, skip it: the next visit tries again."""
    try:
        client.set(key(code), target_url, ex=TTL_SECONDS)
    except redis.RedisError as error:
        log.warning("Redis write failed, not cached: %s", error)
