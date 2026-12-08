"""Issuance queue port (ADR-026). Pure Protocol: no Django or Celery imports."""
from .base import IssuanceQueue

__all__ = ["IssuanceQueue"]
