"""La caché en PostgreSQL cubre lo que antes daba Redis (RNF-14, T-289)."""
import pytest
from django.core.cache import caches
from django.core.management import call_command

from apps.infrastructure.cache.verification import RedisVerificationCache
from config.settings.managed import cache_settings


@pytest.fixture
def database_cache(db, settings):
    settings.CACHES = {"default": cache_settings({"CACHE_BACKEND": "database"})}
    call_command("createcachetable", verbosity=0)
    return caches["default"]


@pytest.mark.rnf("RNF-14")
def test_add_on_database_cache_grants_the_lock_only_once(database_cache):
    assert database_cache.add("issuance-lock:1", "first", 60) is True
    assert database_cache.add("issuance-lock:1", "second", 60) is False
    assert database_cache.get("issuance-lock:1") == "first"


@pytest.mark.rnf("RNF-14")
def test_verification_cache_on_database_invalidates_previous_results(database_cache):
    cache = RedisVerificationCache(
        secret="s", ttl=60, negative_ttl=60, backend=database_cache
    )
    results = iter(["before", "after"])

    def load():
        return next(results)

    assert cache.get_or_load("dni", "12345678", load) == "before"
    assert cache.get_or_load("dni", "12345678", load) == "before"
    cache.invalidate_all()
    assert cache.get_or_load("dni", "12345678", load) == "after"
