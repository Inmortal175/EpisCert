"""Transporte HTTP hacia la pasarela de D1 (RNF-47, ADR-029, T-293)."""
import json
import sqlite3
import threading
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from apps.persistence.d1.transport import HttpTransport
from config.settings.managed import database_settings

pytestmark = pytest.mark.rnf("RNF-47")


class FakeGateway(BaseHTTPRequestHandler):
    """Responde como la pasarela y anota lo que recibe."""

    received: list = []
    reply: dict = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).received.append((self.path, body))
        payload = json.dumps(type(self).reply).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


@pytest.fixture
def gateway():
    FakeGateway.received, FakeGateway.reply = [], {"ok": True}
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGateway)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield HttpTransport(f"http://127.0.0.1:{server.server_port}")
    server.shutdown()
    server.server_close()


def test_read_returns_columns_and_rows_as_tuples(gateway):
    FakeGateway.reply = {"ok": True, "columns": ["id", "id"], "rows": [[1, 2]]}

    result = gateway.query("SELECT a.id, b.id FROM a, b WHERE a.id = ?", [1])

    assert (result.columns, result.rows) == (["id", "id"], [(1, 2)])
    assert FakeGateway.received == [
        ("/query", {"sql": "SELECT a.id, b.id FROM a, b WHERE a.id = ?", "params": [1], "read": True})
    ]


def test_write_reports_changed_rows(gateway):
    FakeGateway.reply = {"ok": True, "changes": 3, "lastRowId": 9}

    result = gateway.query("UPDATE a SET n = ?", [Decimal("1.50")])

    assert (result.changes, result.lastrowid) == (3, 9)
    assert FakeGateway.received[0][1] == {"sql": "UPDATE a SET n = ?", "params": ["1.50"], "read": False}


def test_batch_sends_every_statement_in_one_request(gateway):
    gateway.batch([("DELETE FROM a", []), ("DELETE FROM b WHERE id = ?", [2])])

    assert FakeGateway.received == [
        (
            "/batch",
            {
                "statements": [
                    {"sql": "DELETE FROM a", "params": []},
                    {"sql": "DELETE FROM b WHERE id = ?", "params": [2]},
                ]
            },
        )
    ]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        ("D1_ERROR: UNIQUE constraint failed: a.id: SQLITE_CONSTRAINT", sqlite3.IntegrityError),
        ("D1_ERROR: audit_log_immutable: SQLITE_CONSTRAINT", sqlite3.IntegrityError),
        ("D1_ERROR: no such table: a: SQLITE_ERROR", sqlite3.OperationalError),
    ],
)
def test_database_errors_keep_their_kind(gateway, error, expected):
    FakeGateway.reply = {"ok": False, "error": error}

    with pytest.raises(expected, match=error.split(": ")[1]):
        gateway.batch([("DELETE FROM a", [])])


def test_unreachable_gateway_is_an_operational_error():
    with pytest.raises(sqlite3.OperationalError, match="d1_unreachable"):
        HttpTransport("http://127.0.0.1:1", timeout=1).query("SELECT 1", [])


def test_gateway_url_selects_the_d1_engine():
    database = database_settings({"D1_GATEWAY_URL": "http://d1.internal"})

    assert database["ENGINE"] == "apps.persistence.d1"
    assert database["OPTIONS"] == {"gateway_url": "http://d1.internal"}
