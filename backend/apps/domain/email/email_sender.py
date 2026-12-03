"""Puerto de envío de email (DIP, ADR-020).

El correo de certificado va en texto y en HTML (RN-22.5: sin adjunto; el enlace es el que verifica).
"""
from typing import Protocol


class EmailSender(Protocol):
    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        html_body: str | None = None,
        from_name: str | None = None,
    ) -> None: ...
