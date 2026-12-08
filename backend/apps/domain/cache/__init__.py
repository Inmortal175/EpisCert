"""Verification cache port (ADR-026). Pure Protocol: no Django imports."""
from .base import NullVerificationCache, VerificationCache

__all__ = ["NullVerificationCache", "VerificationCache"]
