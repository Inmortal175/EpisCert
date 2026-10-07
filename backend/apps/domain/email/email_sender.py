"""Puerto de envío de email (DIP, ADR-020)."""
from typing import Protocol


class EmailSender(Protocol):
    def send(self, *, to: str, subject: str, body: str) -> None: ...
