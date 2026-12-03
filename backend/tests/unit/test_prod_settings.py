"""Endurecimiento de settings de producción (ADR-017, RNF-30)."""
import importlib

import pytest
from django.core.exceptions import ImproperlyConfigured

REQUIRED_SECRETS = {
    "SECRET_KEY": "test-secret-key-for-prod-settings-0123456789",
    "JWT_SIGNING_KEY": "test-jwt-signing-key-for-prod-settings-0123456789",
    "DJANGO_FERNET_KEY": "Zu1T0zYt1lqOdLKQqxk0k4QmQq0bY0m6Qy0r3m3d8Zc=",
}


@pytest.fixture
def prod_settings(monkeypatch):
    for name, value in REQUIRED_SECRETS.items():
        monkeypatch.setenv(name, value)
    module = importlib.import_module("config.settings.prod")
    return importlib.reload(module)


@pytest.mark.rnf("RNF-30")
@pytest.mark.parametrize("missing", sorted(REQUIRED_SECRETS))
def test_prod_refuses_to_start_without_required_secret(monkeypatch, missing):
    for name, value in REQUIRED_SECRETS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv(missing, raising=False)
    with pytest.raises(ImproperlyConfigured, match=missing):
        module = importlib.import_module("config.settings.prod")
        importlib.reload(module)


@pytest.mark.rnf("RNF-30")
def test_prod_trusts_forwarded_proto_for_ssl(prod_settings):
    assert prod_settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")


@pytest.mark.rnf("RNF-30")
def test_prod_uses_x_forwarded_host(prod_settings):
    assert prod_settings.USE_X_FORWARDED_HOST is True
