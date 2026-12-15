"""Adaptador de Cloudflare Queues del puerto `IssuanceQueue` (ADR-028).

Publica con la API HTTP, que es la vía para hacerlo fuera de un Worker. Un fallo
se propaga como `OSError` (infraestructura): la promoción queda en `issuing` y
se puede reanudar (RN-09.15).
"""
import json
from collections.abc import Callable
from typing import Any
from urllib.request import Request, urlopen

_API = "https://api.cloudflare.com/client/v4/accounts/{account}/queues/{queue}/messages"
_TIMEOUT_SECONDS = 10


class CloudflareIssuanceQueue:
    def __init__(
        self,
        account_id: str,
        queue_id: str,
        token: str,
        opener: Callable[..., Any] = urlopen,
    ) -> None:
        self._url = _API.format(account=account_id, queue=queue_id)
        self._token = token
        self._open = opener

    def enqueue(self, enrollment_id: Any) -> None:
        request = Request(
            self._url,
            data=json.dumps({"body": {"enrollment_id": str(enrollment_id)}}).encode(),
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with self._open(request, timeout=_TIMEOUT_SECONDS) as response:
            payload = response.read()
        try:
            accepted = json.loads(payload).get("success") is True
        except (ValueError, AttributeError):
            accepted = False
        if not accepted:
            raise OSError("Cloudflare Queues no aceptó el mensaje de emisión.")
