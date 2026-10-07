"""Configuración de email resuelta desde Django settings (para application)."""
from django.conf import settings


class DjangoEmailConfigProvider:
    def rate_limit_per_min(self) -> int:
        return settings.EMAIL_RATE_LIMIT_PER_MIN

    def rate_limit_per_day(self) -> int:
        return settings.EMAIL_RATE_LIMIT_PER_DAY

    def public_base_url(self) -> str:
        return settings.PUBLIC_BASE_URL
