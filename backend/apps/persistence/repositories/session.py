from datetime import datetime
from typing import Any

from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.persistence.models import RevokedSession


class DjangoSessionRepository:
    """Sesiones revocadas en PostgreSQL."""

    def revoke(self, session_id: str, expires_at: datetime) -> None:
        RevokedSession.objects.filter(expires_at__lt=timezone.now()).delete()
        RevokedSession.objects.get_or_create(
            session_id=session_id, defaults={"expires_at": expires_at}
        )

    def is_revoked(self, session_id: str) -> bool:
        return RevokedSession.objects.filter(session_id=session_id).exists()

    def record_refresh_token(self, jti: str, token: str) -> None:
        OutstandingToken.objects.filter(jti=jti).update(token=token)

    def outstanding_refresh_tokens(self, user_id: Any) -> list[str]:
        return list(
            OutstandingToken.objects.filter(
                user_id=user_id, expires_at__gt=timezone.now()
            ).values_list("token", flat=True)
        )
