"""The API token that protects link creation (K8)."""

import secrets

# 32 characters is the floor, so "changeme" or "test" can never reach the
# server (K30). Make one with:
#   python -c 'import secrets; print(secrets.token_urlsafe(32))'
MIN_TOKEN_LENGTH = 32


def check_token_setting(api_token):
    """Raise at startup if the configured token is missing or too short."""
    if not api_token:
        raise RuntimeError("API_TOKEN is not set")
    if len(api_token) < MIN_TOKEN_LENGTH:
        raise RuntimeError(f"API_TOKEN must be at least {MIN_TOKEN_LENGTH} characters")


def has_valid_token(authorization_header, api_token):
    """True if the header is `Bearer <the right token>` (K29)."""
    # "Bearer abc" -> ("Bearer", " ", "abc"); no space -> ("Bearer", "", "")
    scheme, _, given = (authorization_header or "").partition(" ")
    if scheme.lower() != "bearer":  # the scheme name is case-insensitive
        return False
    # compare_digest takes the same time whether the first or the last
    # character differs. A plain == stops at the first difference, and that
    # timing could let an attacker guess the token one character at a time.
    # Bytes, because compare_digest refuses str with non-ASCII characters.
    return secrets.compare_digest(given.encode(), api_token.encode())
