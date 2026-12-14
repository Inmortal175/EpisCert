from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CertificateRepository(Protocol):
    def get(self, certificate_id: Any) -> Any | None:
        """Return the Certificate by id, or None."""
        ...

    def get_by_person_enrollment(self, person_enrollment_id: Any) -> Any | None:
        """Return the Certificate for a PersonEnrollment, or None (INV-06)."""
        ...

    def list_by_person_dni(self, dni: str) -> list[Any]:
        """Return all Certificates of the Person with `dni` (RF-11)."""
        ...

    def create(
        self,
        *,
        person_enrollment: Any,
        template_version: Any,
        data_snapshot: dict,
        pdf_uri: str,
        pdf_sha256: str,
        issued_at: Any,
        order_id: Any = None,
        order_leaf_index: int | None = None,
        order_proof: list[str] | None = None,
    ) -> Any:
        """Persist and return a new Certificate."""
        ...
