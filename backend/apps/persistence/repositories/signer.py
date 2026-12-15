from django.db import IntegrityError, transaction

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import validate_dni
from apps.persistence.locks import lock_row
from apps.persistence.models import Signer


class DjangoSignerRepository:
    """Firmantes autorizados respaldados por el ORM (RF-26, INV-16)."""

    def add(self, *, dni: str, full_name: str, certificate_fingerprint: str = "") -> Signer:
        validate_dni(dni)
        duplicate = DomainError("signer_already_registered", "Ya existe un firmante con ese DNI.")
        try:
            with transaction.atomic():
                # Con bloqueo, porque en D1 la violación del UNIQUE solo aparece al confirmar.
                lock_row(Signer, dni)
                if Signer.objects.filter(dni=dni).exists():
                    raise duplicate
                return Signer.objects.create(
                    dni=dni,
                    full_name=full_name,
                    certificate_fingerprint=certificate_fingerprint,
                )
        except IntegrityError as exc:
            # El UNIQUE de `dni` es la garantía real; el chequeo previo no evita la carrera.
            raise duplicate from exc

    def find_by_dni(self, dni: str) -> Signer | None:
        return Signer.objects.filter(dni=dni).first()

    def active_dnis(self) -> set[str]:
        return set(Signer.objects.filter(active=True).values_list("dni", flat=True))

    def deactivate(self, dni: str) -> None:
        Signer.objects.filter(dni=dni).update(active=False)

    def list_all(self) -> list[Signer]:
        return list(Signer.objects.order_by("full_name", "dni"))
