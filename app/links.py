"""Short links: creating them, and finding where a code points."""

import secrets
import string
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import cache
from app.models import CODE_LENGTH, Link

ALLOWED_SCHEMES = {"http", "https"}
MAX_URL_LENGTH = 2048
# a-z, A-Z, 0-9: 62 characters, so 62**8 (about 218 trillion) codes.
ALPHABET = string.ascii_letters + string.digits
MAX_ATTEMPTS = 5


def is_valid_target(url):
    """True only for an http(s) URL with a host: plain ASCII, no spaces."""
    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH:
        return False
    # The URL ends up in the redirect's Location header (slice 3). A newline
    # there could inject a header, and non-ASCII text can't be sent in one.
    if " " in url or not url.isascii() or not url.isprintable():
        return False
    try:
        parts = urlsplit(url)
        parts.port  # reading the port raises ValueError if it's not 0-65535
    except ValueError:  # e.g. "http://[::1" or "http://example.com:abc"
        return False
    return parts.scheme in ALLOWED_SCHEMES and bool(parts.hostname)


def new_code():
    # secrets, not random: random's output can be predicted from past output.
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def create_link(Session, target_url):
    """Save a new link and return it. Retries if the code is already taken."""
    for _ in range(MAX_ATTEMPTS):
        with Session() as session:
            link = Link(code=new_code(), target_url=target_url)
            session.add(link)
            try:
                session.commit()
            except IntegrityError:
                # Only the UNIQUE constraint on `code` can fail here (the
                # target URL was checked before). The code clashed with an existing one. Leaving the `with`
                # block rolls the failed transaction back; draw a new code.
                continue
            return link
    raise RuntimeError(f"no free code after {MAX_ATTEMPTS} attempts")


def is_valid_code(code):
    """True if `code` could be one of ours: right length, right characters."""
    return len(code) == CODE_LENGTH and all(char in ALPHABET for char in code)


def find_target(Session, redis_client, code):
    """The target URL for `code`, or None if there's no such link.

    Cache-aside: try Redis, then Postgres, then copy what Postgres
    found into Redis so the next visit skips the database.
    """
    target_url = cache.get_target(redis_client, code)
    if target_url is not None:
        return target_url

    with Session() as session:
        # scalar() returns the first column of the first row, or None.
        target_url = session.scalar(select(Link.target_url).where(Link.code == code))
    if target_url is not None:
        cache.save_target(redis_client, code, target_url)
    return target_url
