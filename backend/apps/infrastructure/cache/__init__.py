"""Cache adapters (ADR-026)."""
from .verification import RedisVerificationCache

__all__ = ["RedisVerificationCache"]
