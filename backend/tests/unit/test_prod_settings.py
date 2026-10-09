"""Endurecimiento de settings de producción (ADR-017, RNF-30)."""
import importlib

import pytest


@pytest.fixture
def prod_settings():
    module = importlib.import_module("config.settings.prod")
    return importlib.reload(module)


@pytest.mark.rnf("RNF-30")
def test_prod_trusts_forwarded_proto_for_ssl(prod_settings):
    assert prod_settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")


@pytest.mark.rnf("RNF-30")
def test_prod_uses_x_forwarded_host(prod_settings):
    assert prod_settings.USE_X_FORWARDED_HOST is True
