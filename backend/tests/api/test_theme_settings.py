"""Tests para ThemeSettings singleton (RF-24, INV-13)."""
import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError
from rest_framework.test import APIClient

from apps.persistence.models import ThemeSettings


@pytest.mark.django_db
class TestThemeSettings:
    """Pruebas del modelo ThemeSettings singleton."""

    def test_theme_settings_singleton_default(self):
        """GET /theme-settings devuelve default sin fila en BD."""
        user = User.objects.create_user(username="testuser", password="testpass")
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.get("/api/v1/theme-settings")

        assert response.status_code == 200
        assert response.json()["primary_color"] == "#2563eb"  # default
        # RF-24: siempre hay logo; sin carga, es el logo por defecto del sistema.
        assert response.json()["logo_url"] is not None
        assert response.json()["logo_is_default"] is True

    def test_theme_settings_put_invalid_hex(self):
        """PUT /theme-settings rechaza hex inválido con 400."""
        user = User.objects.create_user(username="testuser", password="testpass")
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.put(
            "/api/v1/theme-settings",
            {"primary_color": "not-a-hex"},
            format="json",
        )

        assert response.status_code == 400
        data = response.json()
        # Verificar que hay errores de validación
        assert "errors" in data or "primary_color" in data

    def test_theme_settings_put_valid_hex(self):
        """PUT /theme-settings acepta hex válido (#RRGGBB)."""
        user = User.objects.create_user(username="testuser", password="testpass")
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.put(
            "/api/v1/theme-settings",
            {"primary_color": "#ff0000"},
            format="json",
        )

        assert response.status_code == 200
        assert response.json()["primary_color"] == "#ff0000"

    def test_theme_settings_singleton_constraint(self):
        """Solo puede existir una fila con id=1 (singleton)."""
        # Crear una fila
        ts1 = ThemeSettings.objects.create(id=1, primary_color="#ff0000")
        assert ts1.id == 1

        # Intentar crear otra con id=2 debe fallar en la BD por el CHECK constraint
        with pytest.raises(IntegrityError):
            ThemeSettings.objects.create(id=2, primary_color="#00ff00")
