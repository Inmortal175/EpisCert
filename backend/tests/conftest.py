"""Fixtures compartidas de la suite de tests."""
import os

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _clear_cache():
    """Aísla el estado del cache (throttling) entre tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def admin_user(db):
    """Administrador autenticado (único rol del sistema, single-tenant)."""
    from django.contrib.auth import get_user_model

    user_model = get_user_model()
    return user_model.objects.create_user(
        username="admin",
        password="admin-pass-123",
    )


@pytest.fixture
def storage_tmp(tmp_path, settings):
    """Redirect storage roots to a per-test temporary directory."""
    settings.MEDIA_ROOT = tmp_path
    settings.STORAGE_ROOT = str(tmp_path)
    return tmp_path


if os.environ.get("D1_SUITE"):
    from tests.d1_suite import (  # noqa: F401
        _django_db_helper,
        d1_template,
        pytest_collection_modifyitems,
    )
