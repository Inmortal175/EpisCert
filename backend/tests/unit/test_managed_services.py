"""Base de datos y caché gestionadas por variables de entorno (RNF-14, T-289)."""
import pytest
from django.core.exceptions import ImproperlyConfigured

from config.settings.managed import cache_settings, database_settings


@pytest.mark.rnf("RNF-14")
def test_database_without_new_variables_keeps_current_behavior():
    database = database_settings({"POSTGRES_HOST": "postgres"})

    assert database["HOST"] == "postgres"
    assert database["PORT"] == "5432"
    assert database["CONN_MAX_AGE"] == 60
    assert database["OPTIONS"] == {}
    assert database["DISABLE_SERVER_SIDE_CURSORS"] is False


@pytest.mark.rnf("RNF-14")
def test_database_with_ssl_variables_passes_them_to_libpq():
    database = database_settings(
        {"POSTGRES_SSLMODE": "verify-full", "POSTGRES_SSLROOTCERT": "/etc/ssl/certs/ca.crt"}
    )

    assert database["OPTIONS"] == {
        "sslmode": "verify-full",
        "sslrootcert": "/etc/ssl/certs/ca.crt",
    }


@pytest.mark.rnf("RNF-14")
def test_database_behind_transaction_pooler_disables_server_side_cursors():
    database = database_settings({"DB_POOLED": "true", "POSTGRES_PORT": "6432"})

    assert database["DISABLE_SERVER_SIDE_CURSORS"] is True
    assert database["PORT"] == "6432"


@pytest.mark.rnf("RNF-14")
def test_cache_defaults_to_redis():
    cache = cache_settings({"REDIS_URL": "redis://example:6379/0"})

    assert cache["BACKEND"] == "django.core.cache.backends.redis.RedisCache"
    assert cache["LOCATION"] == "redis://example:6379/0"


@pytest.mark.rnf("RNF-14")
def test_cache_database_backend_keeps_enough_entries():
    cache = cache_settings({"CACHE_BACKEND": "database"})

    assert cache["BACKEND"] == "django.core.cache.backends.db.DatabaseCache"
    assert cache["LOCATION"] == "django_cache"
    assert cache["OPTIONS"]["MAX_ENTRIES"] >= 100_000


@pytest.mark.rnf("RNF-14")
def test_cache_unknown_backend_refuses_to_start():
    with pytest.raises(ImproperlyConfigured, match="CACHE_BACKEND"):
        cache_settings({"CACHE_BACKEND": "memcached"})
