"""Puerto de firmantes autorizados (RF-26, INV-16)."""
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SignerRepository(Protocol):
    def add(self, *, dni: str, full_name: str, certificate_fingerprint: str = "") -> Any:
        """Registra un firmante. `invalid_dni` o `signer_already_registered` si no procede."""
        ...

    def find_by_dni(self, dni: str) -> Any | None: ...

    def active_dnis(self) -> set[str]:
        """DNI de los firmantes autorizados hoy (los desactivados no cuentan)."""
        ...

    def deactivate(self, dni: str) -> None:
        """Quita la autorización conservando el historial de sus firmas."""
        ...

    def list_all(self) -> list[Any]:
        """Todos los firmantes, activos o no, por nombre."""
        ...
