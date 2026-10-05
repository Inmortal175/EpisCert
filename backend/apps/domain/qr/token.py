import secrets


def generate_token() -> str:
    """Return an opaque, URL-safe token with >= 256 bits of entropy (INV-07)."""
    return secrets.token_urlsafe(32)
