from django.db.models import F

from apps.persistence.models import VerificationToken


class DjangoVerificationTokenRepository:
    """VerificationToken repository backed by the Django ORM."""

    def create(self, *, certificate, token: str) -> VerificationToken:
        return VerificationToken.objects.create(certificate=certificate, token=token)

    def find_by_token(self, token: str) -> VerificationToken | None:
        return (
            VerificationToken.objects.select_related(
                "certificate__template_version__template__certificate_type",
                "certificate__revocation",
            )
            .filter(token=token)
            .first()
        )

    def increment_scan_count(self, token_id) -> None:
        # Atomic UPDATE to avoid lost updates under concurrent scans (RF-12).
        VerificationToken.objects.filter(id=token_id).update(
            scan_count=F("scan_count") + 1
        )
