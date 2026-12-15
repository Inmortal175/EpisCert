from datetime import UTC, datetime

from django.db import IntegrityError, transaction

from apps.persistence.locks import lock_row
from apps.persistence.models import CertificateType, CertificateTypeSequence

MAX_ATTEMPTS = 3


class DjangoCertificateTypeRepository:
    """CertificateType repository backed by the Django ORM (ADR-019)."""

    def create_with_generated_code(
        self, *, name: str, description: str = "", active: bool = True
    ) -> CertificateType:
        """Crea un CertificateType con `code` `CT-{YYYY}-{NNNN}` autogenerado.

        Usa `SELECT ... FOR UPDATE` sobre la secuencia anual para evitar
        race conditions; reintenta ante colisión (año nuevo concurrente).
        """
        last_error: IntegrityError | None = None
        for _ in range(MAX_ATTEMPTS):
            try:
                year = datetime.now(UTC).year
                CertificateTypeSequence.objects.get_or_create(
                    year=year, defaults={"last_value": 0}
                )
                with transaction.atomic():
                    lock_row(CertificateTypeSequence, year)
                    sequence = (
                        CertificateTypeSequence.objects.select_for_update().get(
                            year=year
                        )
                    )
                    sequence.last_value += 1
                    sequence.save(update_fields=["last_value"])
                    code = f"CT-{year}-{sequence.last_value:04d}"
                    return CertificateType.objects.create(
                        code=code,
                        name=name,
                        description=description,
                        active=active,
                    )
            except IntegrityError as exc:  # colisión de carrera: reintentar
                last_error = exc

        raise last_error if last_error is not None else IntegrityError(
            "could not generate certificate type code"
        )
