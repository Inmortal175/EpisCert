from apps.persistence.models import EmailLog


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
