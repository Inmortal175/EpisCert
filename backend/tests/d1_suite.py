"""Corre la suite existente sobre el motor de D1 (T-293).

`D1_SUITE=1 pytest --ds=config.settings.test_sqlite`: cada prueba recibe una copia nueva de la
base ya migrada, así que no hace falta `flush` (bloqueado por las tablas inmutables).
"""
import shutil

import pytest
from django.core.management import call_command
from django.db import connections

_SYNC = "en D1 la emisión va siempre por la cola (RN-09.23)"
_WRAPPER = "depende de la transacción con la que pytest-django aísla cada prueba"
_SCHEMA = "createcachetable: el esquema de D1 no se administra con este motor"
NOT_APPLICABLE = {
    "tests/api/test_enrollments.py::test_issue_creates_certificates": _SYNC,
    "tests/api/test_enrollments.py::test_issue_is_idempotent": _SYNC,
    "tests/api/test_enrollments.py::test_issue_returns_batch_result": _SYNC,
    "tests/api/test_issue_async.py::test_issue_when_batch_within_threshold_stays_synchronous": _SYNC,
    "tests/api/test_issue_async.py::test_issue_when_batch_over_threshold_returns_202_and_marks_issuing": (
        _WRAPPER
    ),
    "tests/integration/test_issuance_async.py::test_request_issue_when_pending_within_threshold_runs_synchronously": (
        _SYNC
    ),
    "tests/integration/test_issuance_async.py::test_request_issue_when_not_committed_does_not_enqueue_yet": (
        _WRAPPER
    ),
    "tests/integration/test_verification_cache.py::test_change_when_not_committed_does_not_invalidate": (
        _WRAPPER
    ),
    "tests/integration/test_database_cache.py::test_add_on_database_cache_grants_the_lock_only_once": _SCHEMA,
    "tests/integration/test_database_cache.py::test_verification_cache_on_database_invalidates_previous_results": (
        _SCHEMA
    ),
}


def pytest_collection_modifyitems(items):
    for item in items:
        if reason := NOT_APPLICABLE.get(item.nodeid):
            item.add_marker(pytest.mark.skip(reason=f"D1: {reason}"))


def _use(**changes) -> dict:
    previous = dict(connections.settings["default"])
    connections["default"].close()
    connections.settings["default"].update(changes)
    del connections["default"]
    return previous


@pytest.fixture(scope="session")
def d1_template(django_db_blocker, tmp_path_factory):
    path = tmp_path_factory.mktemp("d1") / "template.sqlite3"
    with django_db_blocker.unblock():
        _use(NAME=str(path))
        call_command("migrate", verbosity=0)
        connections["default"].close()
    return path


@pytest.fixture
def _django_db_helper(d1_template, django_db_blocker, tmp_path):
    """Sustituye al de pytest-django, que aísla cada prueba con una transacción."""
    database = tmp_path / "d1.sqlite3"
    shutil.copy(d1_template, database)
    with django_db_blocker.unblock():
        previous = _use(
            ENGINE="apps.persistence.d1", NAME=str(database), OPTIONS={"lease_wait": 0.5}
        )
        yield
        _use(**previous)
