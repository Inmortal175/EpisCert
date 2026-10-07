"""CertificateType application service (RF-01, INV-11, ADR-019)."""
from typing import Any

from apps.application.registry import get_repository


class CertificateTypeService:
    """Crea tipos de certificado con `code` autogenerado por el servidor."""

    def __init__(self, certificate_type_repository: Any | None = None) -> None:
        self._certificate_types = (
            certificate_type_repository or get_repository("certificate_type")
        )

    def create(self, *, name: str, description: str = "", active: bool = True):
        return self._certificate_types.create_with_generated_code(
            name=name, description=description, active=active
        )
