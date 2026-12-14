"""Sonda de red para decidir si el backend puede correr en Cloudflare Containers.

Corre DENTRO del contenedor y comprueba lo que el backend necesita para funcionar:
salida TCP a PostgreSQL, a Redis, a SMTP y HTTP a RENIEC. No usa dependencias externas.
GET /health  -> 200 «ok» (sonda de vida)
GET /probe   -> JSON con el resultado de cada destino (DNS, TCP y tiempo en ms)
Destinos extra: variable PROBE_TARGETS="host:puerto,host:puerto".
"""
import json
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

DEFAULT_TARGETS = [
    "smtp.gmail.com:587",       # correo (RF-22)
    "ocsp.reniec.gob.pe:80",    # revocación OCSP de RENIEC (RN-26.27)
    "example.com:443",          # salida HTTPS general
]
TIMEOUT = 6.0


def probe_target(target: str, timeout: float = TIMEOUT) -> dict:
    host, _, port_text = target.rpartition(":")
    result: dict = {"target": target}
    started = time.monotonic()
    try:
        address = socket.getaddrinfo(host, int(port_text), type=socket.SOCK_STREAM)[0][4][0]
        result["dns"] = address
    except (OSError, ValueError) as exc:
        result.update(ok=False, stage="dns", error=f"{type(exc).__name__}: {exc}")
        return result
    try:
        with socket.create_connection((host, int(port_text)), timeout=timeout) as connection:
            connection.settimeout(timeout)
            result["ok"] = True
            result["stage"] = "tcp"
            if port_text == "587":
                result["banner"] = connection.recv(80).decode("latin-1", "replace").strip()
    except OSError as exc:
        result.update(ok=False, stage="tcp", error=f"{type(exc).__name__}: {exc}")
    result["ms"] = round((time.monotonic() - started) * 1000)
    return result


def run_probe() -> dict:
    extra = [t.strip() for t in os.environ.get("PROBE_TARGETS", "").split(",") if t.strip()]
    results = [probe_target(t) for t in DEFAULT_TARGETS + extra]
    return {"ok": all(r.get("ok") for r in results), "results": results}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - API de http.server
        if self.path == "/health":
            self._send(200, b"ok", "text/plain")
        elif self.path == "/probe":
            self._send(200, json.dumps(run_probe(), indent=2).encode())
        else:
            self._send(404, b'{"error":"not_found"}')


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()  # noqa: S104
