from django.db.models import Q
from django.db.models.functions import Coalesce

from apps.persistence.models import EmailLog


def _smtp_attempts_since(since):
    """Intentos que llegaron a SMTP (envío correcto o fallo SMTP) desde `since`."""
    return (
        EmailLog.objects.filter(Q(status="sent") | Q(status="error", reason="send_error"))
        .annotate(attempt_at=Coalesce("sent_at", "created_at"))
        .filter(attempt_at__gte=since)
    )


class DjangoEmailLogRepository:
    """EmailLog repository backed by the Django ORM."""

    def create(
        self,
        *,
        certificate_id=None,
        email: str = "",
        status: str,
        reason: str = "",
        error: str = "",
        sent_at=None,
    ) -> EmailLog:
        return EmailLog.objects.create(
            certificate_id=certificate_id,
            email=email,
            status=status,
            reason=reason,
            error=error,
            sent_at=sent_at,
        )

    def exists_sent(self, *, certificate_id, email: str) -> bool:
        return EmailLog.objects.filter(
            certificate_id=certificate_id,
            email=email,
            status="sent",
        ).exists()

    def count_smtp_attempts_since(self, since) -> int:
        return _smtp_attempts_since(since).count()

    def oldest_smtp_attempt_since(self, since):
        """Instante del intento SMTP más antiguo desde `since`, o None."""
        return (
            _smtp_attempts_since(since)
            .order_by("attempt_at")
            .values_list("attempt_at", flat=True)
            .first()
        )
