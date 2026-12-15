"""Comprobaciones de RNF-47 contra D1, desde un contenedor y por HTTP (T-292).

Uso: python probe.py <dump.json> <url-del-worker>
Sale con código 1 si alguna comprobación falla.
"""
import json
import sys
import urllib.request

URL = sys.argv[2]
FAILURES = []

def call(statements, mode="single"):
    body = json.dumps(
        {"mode": mode, "statements": [_statement(s) for s in statements]}
    ).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def _statement(item):
    return {"sql": item} if isinstance(item, str) else {"sql": item[0], "params": item[1]}


def query(sql, params=()):
    return call([(sql, list(params))])


def count(table):
    return query(f"SELECT COUNT(*) AS n FROM {table}")["results"][0]["rows"][0]["n"]


def check(name, passed, detail=""):
    print(f"[{'OK' if passed else 'FALLA'}] {name}" + (f" -> {detail}" if detail else ""))
    if not passed:
        FAILURES.append(name)


def rejected(name, sql, expected):
    response = query(sql)
    error = response.get("error", "sin error")
    check(name, not response["ok"] and expected in error, error)


def load_schema(dump):
    for label, statements in (("tablas", dump["table"]), ("índices", dump["index"])):
        errors = [r["error"] for r in (query(s) for s in statements) if not r["ok"]]
        check(f"crear {len(statements)} {label}", not errors, "; ".join(errors[:3]))
    # Los datos van antes que los triggers: ya contienen una plantilla publicada.
    response = call(["PRAGMA defer_foreign_keys = true", *dump["data"]], mode="batch")
    check(
        f"cargar {len(dump['data'])} filas en un solo batch()",
        response["ok"],
        response.get("error", ""),
    )
    errors = [r["error"] for r in (query(s) for s in dump["trigger"]) if not r["ok"]]
    check(f"crear {len(dump['trigger'])} triggers", not errors, "; ".join(errors[:3]))


def probe_triggers():
    published = ("field_placement", "image_placement", "paragraph_format")
    for table in published:
        rejected(f"{table}: UPDATE rechazado", f"UPDATE {table} SET id = id", "immutable_after_publish")
        rejected(f"{table}: DELETE rechazado", f"DELETE FROM {table}", "immutable_after_publish")
    for table in ("email_log", "audit_log", "order_signature", "order_leaf"):
        rejected(f"{table}: UPDATE rechazado", f"UPDATE {table} SET id = id", f"{table}_immutable")
        rejected(f"{table}: DELETE rechazado", f"DELETE FROM {table}", f"{table}_immutable")
    rejected(
        "issuance_order: cambiar la raíz rechazado",
        f"UPDATE issuance_order SET data_root = '{'c' * 64}'",
        "issuance_order_immutable",
    )
    rejected("issuance_order: DELETE rechazado", "DELETE FROM issuance_order", "issuance_order_immutable")
    response = query("UPDATE issuance_order SET voided_at = '2026-12-14', void_reason = 'prueba'")
    check("issuance_order: anular sí se permite", response["ok"], response.get("error", ""))
    rejected(
        "INV-09: campo de otro tipo de certificado",
        "INSERT INTO field_placement (id, template_version_id, field_definition_id, page, "
        "x_ratio, y_ratio, w_ratio, h_ratio, z_index, rotation) "
        "SELECT 'x', v.id, f.id, 1, 0.1, 0.1, 0.1, 0.1, 0, 0 FROM template_version v, "
        "field_definition f WHERE v.published_at IS NULL AND f.key = 'ajeno'",
        "field_definition_wrong_type",
    )


def probe_checks():
    """Las 5 restricciones de formato (RNF-47)."""
    bad = "Z" * 64
    rejected("signer: DNI con letras", "UPDATE signer SET dni = '8765432X'", "ck_signer_dni_format")
    rejected("signer: DNI corto", "UPDATE signer SET dni = '1234567'", "ck_signer_dni_format")
    rejected(
        "signer: huella inválida",
        f"UPDATE signer SET certificate_fingerprint = '{bad}'",
        "ck_signer_fingerprint_format",
    )
    for column, constraint in (
        ("data_root", "ck_issuance_order_data_root"),
        ("order_salt", "ck_issuance_order_salt"),
    ):
        columns = (
            "id, enrollment_id, template_version_id, template_version_sha256, code, "
            "participants_count, data_root, order_salt, required_signatures, pdf_uri, "
            "pdf_sha256, void_reason, created_at, updated_at"
        )
        values = columns.replace("id, enrollment", "'x', enrollment", 1).replace("code", "'X'")
        values = values.replace(column, f"'{bad}'")
        rejected(
            f"issuance_order: {column} inválido",
            f"INSERT INTO issuance_order ({columns}) SELECT {values} FROM issuance_order",
            constraint,
        )
    rejected(
        "order_leaf: hoja inválida",
        "INSERT INTO order_leaf (id, order_id, person_enrollment_id, leaf_index, leaf_hash) "
        f"SELECT 'x', order_id, person_enrollment_id, 9, '{bad}' FROM order_leaf",
        "ck_order_leaf_hash",
    )
    response = query("UPDATE signer SET dni = '00000001'")
    check("signer: DNI válido aceptado", response["ok"], response.get("error", ""))


def probe_parameters():
    for total, expected in ((100, True), (101, False)):
        response = query(
            f"SELECT 1 WHERE 1 IN ({','.join('?' * total)})", list(range(total))
        )
        label = "aceptados" if expected else "rechazados"
        check(f"{total} parámetros {label}", response["ok"] is expected, response.get("error", ""))


def insert_type(code):
    return (
        "INSERT INTO certificate_type (id, code, name, description, active, created_at, updated_at) "
        "SELECT ?, ?, name, description, active, created_at, updated_at FROM certificate_type "
        "WHERE code = 'PY'",
        [code, code],
    )


def probe_batch():
    before = count("certificate_type")
    response = call([insert_type("B1"), insert_type("PY")], mode="batch")
    check(
        "batch(): una restricción violada deshace todo",
        not response["ok"] and count("certificate_type") == before,
        response.get("error", ""),
    )
    response = call([insert_type("B2"), "DELETE FROM audit_log"], mode="batch")
    check(
        "batch(): un trigger que aborta deshace todo",
        not response["ok"] and count("certificate_type") == before,
        response.get("error", ""),
    )
    response = call(
        [insert_type("B3"), "SELECT COUNT(*) AS n FROM certificate_type"], mode="batch"
    )
    seen = response["results"][1]["rows"][0]["n"] if response["ok"] else None
    check("batch(): una lectura ve las escrituras previas del mismo lote", seen == before + 1)
    response = call(
        ["UPDATE certificate_type SET name = 'z' WHERE code = 'no-existe'", insert_type("B4")],
        mode="batch",
    )
    check(
        "batch(): un UPDATE condicional sin filas NO deshace el resto (no sirve solo como guarda)",
        response["ok"] and response["results"][0]["changes"] == 0
        and count("certificate_type") == before + 2,
    )
    query("CREATE TABLE probe_guard (ok INTEGER CONSTRAINT ck_guard CHECK (ok = 1))")
    response = call(
        [
            insert_type("B5"),
            "INSERT INTO probe_guard SELECT 0 WHERE NOT EXISTS "
            "(SELECT 1 FROM certificate_type WHERE code = 'no-existe')",
        ],
        mode="batch",
    )
    check(
        "batch(): guarda con CHECK deshace todo si la condición no se cumple",
        not response["ok"] and count("certificate_type") == before + 2,
        response.get("error", ""),
    )
    response = query("BEGIN")
    check("transacción interactiva (BEGIN) no disponible", not response["ok"], response.get("error", ""))


def main():
    with open(sys.argv[1], encoding="utf-8") as source:
        dump = json.load(source)
    load_schema(dump)
    probe_triggers()
    probe_checks()
    probe_parameters()
    probe_batch()
    print(f"\n{len(FAILURES)} comprobaciones fallidas")
    sys.exit(1 if FAILURES else 0)


main()
