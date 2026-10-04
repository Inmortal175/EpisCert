"""Fixtures compartidas de la suite de tests."""
import pytest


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
    """Redirige MEDIA_ROOT a un directorio temporal por test."""
    settings.MEDIA_ROOT = tmp_path
    return tmp_path
