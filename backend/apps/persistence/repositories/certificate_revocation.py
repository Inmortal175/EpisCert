from apps.persistence.models import CertificateRevocation


class DjangoCertificateRevocationRepository:
    """CertificateRevocation repository backed by the Django ORM."""

    def exists_for_certificate(self, certificate_id) -> bool:
        return CertificateRevocation.objects.filter(
            certificate_id=certificate_id
        ).exists()

    def create(self, *, certificate, reason, revoked_at, revoked_by=""):
        return CertificateRevocation.objects.create(
            certificate=certificate,
            reason=reason,
            revoked_at=revoked_at,
            revoked_by=revoked_by,
        )
