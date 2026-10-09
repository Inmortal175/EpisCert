from django.db import IntegrityError

from apps.domain.exceptions import DomainError
from apps.persistence.models import CertificateRevocation


class DjangoCertificateRevocationRepository:
    """CertificateRevocation repository backed by the Django ORM."""

    def exists_for_certificate(self, certificate_id) -> bool:
        return CertificateRevocation.objects.filter(
            certificate_id=certificate_id
        ).exists()

    def create(self, *, certificate, reason, revoked_at, revoked_by=""):
        try:
            return CertificateRevocation.objects.create(
                certificate=certificate,
                reason=reason,
                revoked_at=revoked_at,
                revoked_by=revoked_by,
            )
        except IntegrityError as exc:
            # RN-13.1: el OneToOne es la garantía real. Si dos revocaciones
            # concurrentes pasan el chequeo previo, la segunda debe traducirse
            # a un error de dominio (409) y no a un 500.
            raise DomainError("already_revoked") from exc
