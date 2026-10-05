from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class FieldDefinitionRepository(Protocol):
    def list_for_certificate_type(self, certificate_type_id: Any) -> list[Any]:
        """Return all FieldDefinitions of a CertificateType."""
        ...

    def list_required(self, certificate_type_id: Any) -> list[Any]:
        """Return the required FieldDefinitions of a CertificateType."""
        ...
