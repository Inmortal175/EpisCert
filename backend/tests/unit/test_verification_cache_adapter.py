"""Redis verification cache adapter (RF-11, RN-11.11, RN-11.12, RN-11.14, ADR-026)."""
import logging

import pytest
from django.core.cache import cache

from apps.domain.cache import VerificationCache
from apps.infrastructure.cache import RedisVerificationCache
from apps.infrastructure.cache.verification import GENERATION_KEY

pytestmark = [pytest.mark.rf("RF-11")]


@pytest.fixture
def adapter():
    return RedisVerificationCache(secret="test-secret", ttl=60, negative_ttl=5)


class _BrokenCache:
    def __getattr__(self, name):
        def _fail(*args, **kwargs):
            raise ConnectionError("redis down")

        return _fail


def _counting_loader(value):
    calls = []

    def _load():
        calls.append(1)
        return value

    return _load, calls


def test_adapter_when_built_satisfies_domain_port(adapter):
    assert isinstance(adapter, VerificationCache)


def test_get_or_load_when_miss_calls_loader_and_stores(adapter):
    load, calls = _counting_loader({"result": "ok"})

    assert adapter.get_or_load("dni", "12345678", load) == {"result": "ok"}
    assert adapter.get_or_load("dni", "12345678", load) == {"result": "ok"}
    assert len(calls) == 1


def test_get_or_load_when_kinds_differ_keeps_entries_separate(adapter):
    adapter.get_or_load("dni", "12345678", lambda: "by-dni")

    assert adapter.get_or_load("token", "12345678", lambda: "by-token") == "by-token"


def test_get_or_load_when_stored_never_writes_plain_value_in_key(adapter):
    adapter.get_or_load("dni", "87654321", lambda: "payload")

    keys = list(cache._cache.keys())  # LocMemCache (settings de test)
    assert keys
    assert all("87654321" not in key for key in keys)


def test_invalidate_all_when_called_makes_previous_entries_miss(adapter):
    adapter.get_or_load("dni", "12345678", lambda: "old")

    adapter.invalidate_all()

    assert adapter.get_or_load("dni", "12345678", lambda: "new") == "new"


def test_invalidate_all_when_called_uses_unpredictable_generation(adapter):
    adapter.invalidate_all()
    first = cache.get(GENERATION_KEY)
    adapter.invalidate_all()
    second = cache.get(GENERATION_KEY)

    assert first != second
    assert not str(first).isdigit()


def test_generation_when_lost_does_not_resurrect_old_entries(adapter):
    adapter.get_or_load("dni", "12345678", lambda: "old")

    cache.delete(GENERATION_KEY)  # Redis reiniciado o clave expulsada

    assert adapter.get_or_load("dni", "12345678", lambda: "new") == "new"


def test_get_or_load_when_invalidated_during_load_does_not_store_stale_data(adapter):
    """Generation is read before the loader: stale reads land in the old one."""

    def _load_while_admin_revokes():
        adapter.invalidate_all()  # el commit del admin ocurre durante la lectura
        return "stale"

    assert adapter.get_or_load("dni", "12345678", _load_while_admin_revokes) == "stale"
    assert adapter.get_or_load("dni", "12345678", lambda: "fresh") == "fresh"


def test_get_or_load_when_negative_uses_short_ttl(adapter, monkeypatch):
    timeouts = []
    original_set = cache.set
    monkeypatch.setattr(
        cache,
        "set",
        lambda key, value, timeout=None: timeouts.append(timeout)
        or original_set(key, value, timeout),
    )

    adapter.get_or_load("dni", "00000000", lambda: "miss", is_negative=lambda p: True)
    adapter.get_or_load("dni", "11111111", lambda: "hit")

    assert timeouts[-2:] == [5, 60]


def test_get_or_load_when_backend_fails_uses_loader_and_logs_warning(caplog):
    broken = RedisVerificationCache(secret="s", ttl=60, backend=_BrokenCache())

    with caplog.at_level(logging.WARNING):
        assert broken.get_or_load("dni", "12345678", lambda: "from-db") == "from-db"

    assert any(record.levelno == logging.WARNING for record in caplog.records)


def test_invalidate_all_when_backend_keeps_failing_logs_error(caplog):
    broken = RedisVerificationCache(secret="s", ttl=60, backend=_BrokenCache())

    with caplog.at_level(logging.WARNING):
        broken.invalidate_all()

    assert any(record.levelno == logging.ERROR for record in caplog.records)
