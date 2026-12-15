"""Motor de Django para D1 sobre SQLite local (RNF-47, ADR-029, T-293).

El transporte local reproduce lo que D1 ofrece: consultas sueltas y lotes atómicos,
sin transacciones interactivas.
"""
import sqlite3

import pytest
from django.db import IntegrityError, OperationalError, connections, transaction

from apps.persistence.d1.errors import PendingReadError, UnsupportedInTransactionError
from apps.persistence.d1.lease import LEASE_SCHEMA

pytestmark = pytest.mark.rnf("RNF-47")

ALIAS = "d1_probe"
SCHEMA = (
    "CREATE TABLE item (code text PRIMARY KEY, qty integer NOT NULL)",
    "CREATE TABLE other (code text PRIMARY KEY)",
    "CREATE TABLE django_session (id integer PRIMARY KEY AUTOINCREMENT, data text)",
    *LEASE_SCHEMA,
)


@pytest.fixture
def database(tmp_path, django_db_blocker):
    path = tmp_path / "d1.sqlite3"
    with sqlite3.connect(path) as setup:
        for statement in SCHEMA:
            setup.execute(statement)
    connections.settings[ALIAS] = {
        **connections.settings["default"],
        "ENGINE": "apps.persistence.d1",
        "NAME": str(path),
        "OPTIONS": {"lease_wait": 0.2},
    }
    with django_db_blocker.unblock():
        yield path
        connections[ALIAS].close()
    del connections[ALIAS]
    del connections.settings[ALIAS]


def run(sql, params=None):
    with connections[ALIAS].cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def insert(code, qty=1):
    run("INSERT INTO item (code, qty) VALUES (%s, %s)", [code, qty])


def stored(path, sql="SELECT code FROM item ORDER BY code"):
    """Lo que ve otro proceso."""
    with sqlite3.connect(path) as reader:
        return [row[0] for row in reader.execute(sql)]


def atomic():
    return transaction.atomic(using=ALIAS)


def test_statement_outside_a_transaction_is_written_at_once(database):
    insert("a")

    assert stored(database) == ["a"]


def test_writes_are_sent_together_when_the_transaction_commits(database):
    with atomic():
        insert("a")
        insert("b")
        assert stored(database) == []

    assert stored(database) == ["a", "b"]


def test_exception_discards_every_write(database):
    with pytest.raises(RuntimeError), atomic():
        insert("a")
        raise RuntimeError

    assert stored(database) == []


def test_nested_block_that_fails_discards_only_its_writes(database):
    with atomic():
        insert("a")
        with pytest.raises(RuntimeError), atomic():
            insert("b")
            raise RuntimeError
        insert("c")

    assert stored(database) == ["a", "c"]


def test_constraint_violation_at_commit_applies_nothing(database):
    insert("a")

    with pytest.raises(IntegrityError), atomic():
        insert("b")
        insert("a")

    assert stored(database) == ["a"]


def test_reading_a_table_with_pending_writes_is_an_error(database):
    with pytest.raises(PendingReadError), atomic():
        insert("a")
        run("SELECT code FROM item")

    assert stored(database) == []


def test_reading_another_table_is_allowed(database):
    with atomic():
        insert("a")
        assert run("SELECT code FROM other") == []


def test_library_tables_are_written_at_once_and_return_their_id(database):
    with atomic():
        with connections[ALIAS].cursor() as cursor:
            cursor.execute("INSERT INTO django_session (data) VALUES (%s)", ["x"])
            assert cursor.lastrowid == 1
        assert run("SELECT data FROM django_session") == [("x",)]


def test_asking_for_the_id_of_a_pending_insert_is_an_error(database):
    with pytest.raises(UnsupportedInTransactionError), atomic():
        with connections[ALIAS].cursor() as cursor:
            cursor.execute("INSERT INTO item (code, qty) VALUES (%s, %s)", ["a", 1])
            _ = cursor.lastrowid


def test_more_than_100_parameters_are_accepted(database):
    codes = [f"c{n}" for n in range(150)]
    insert("c149")
    insert("it's")
    marks = ", ".join(["%s"] * 151)

    rows = run(f"SELECT code FROM item WHERE code IN ({marks}) ORDER BY code", [*codes, "it's"])

    assert [row[0] for row in rows] == ["c149", "it's"]


def test_lease_blocks_a_second_holder(database):
    other = sqlite3.connect(database, isolation_level=None)
    other.execute("INSERT INTO write_lease VALUES ('item:1', 'otro', 9999999999)")

    with pytest.raises(OperationalError, match="lease_busy"), atomic():
        connections[ALIAS].acquire_lease("item:1")


def test_lease_is_released_when_the_transaction_ends(database):
    with atomic():
        connections[ALIAS].acquire_lease("item:1")
        connections[ALIAS].acquire_lease("item:1")
        insert("a")

    assert stored(database, "SELECT key FROM write_lease") == []


def test_expired_lease_can_be_taken(database):
    with sqlite3.connect(database) as other:
        other.execute("INSERT INTO write_lease VALUES ('item:1', 'otro', 1)")

    with atomic():
        connections[ALIAS].acquire_lease("item:1")
        insert("a")

    assert stored(database) == ["a"]


def test_losing_the_lease_before_commit_applies_nothing(database):
    with pytest.raises(OperationalError, match="lease_lost"), atomic():
        connections[ALIAS].acquire_lease("item:1")
        insert("a")
        with sqlite3.connect(database) as thief:
            thief.execute("UPDATE write_lease SET owner = 'otro'")

    assert stored(database) == []
