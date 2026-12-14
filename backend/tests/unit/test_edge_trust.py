"""Confianza en el borde (Cloudflare Worker): IP real del cliente y aislamiento (RNF-30)."""
import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from rest_framework.test import APIRequestFactory

from apps.api.edge import EdgeSecretMiddleware
from apps.api.net import axes_client_ip, client_ip
from apps.api.throttling import PublicIPThrottle

SECRET = "s3cret-de-borde-con-longitud-suficiente"


def _request(path="/api/v1/x", remote="198.51.100.7", **headers):
    meta = {"REMOTE_ADDR": remote}
    meta.update(headers)
    return RequestFactory().get(path, **meta)


@pytest.mark.rnf("RNF-30")
def test_client_ip_uses_edge_header_when_secret_matches(settings):
    settings.EDGE_SECRET = SECRET
    request = _request(HTTP_X_EDGE_SECRET=SECRET, HTTP_X_CLIENT_IP="203.0.113.9")
    assert client_ip(request) == "203.0.113.9"


@pytest.mark.rnf("RNF-30")
def test_client_ip_ignores_edge_header_when_secret_is_wrong(settings):
    settings.EDGE_SECRET = SECRET
    request = _request(HTTP_X_EDGE_SECRET="otro", HTTP_X_CLIENT_IP="203.0.113.9")
    assert client_ip(request) == "198.51.100.7"


@pytest.mark.rnf("RNF-30")
def test_client_ip_ignores_edge_header_when_no_secret_configured(settings):
    settings.EDGE_SECRET = ""
    request = _request(HTTP_X_EDGE_SECRET="", HTTP_X_CLIENT_IP="203.0.113.9")
    assert client_ip(request) == "198.51.100.7"


@pytest.mark.rnf("RNF-30")
def test_client_ip_rejects_malformed_edge_ip(settings):
    settings.EDGE_SECRET = SECRET
    request = _request(HTTP_X_EDGE_SECRET=SECRET, HTTP_X_CLIENT_IP="no-es-una-ip")
    assert client_ip(request) == "198.51.100.7"


@pytest.mark.rnf("RNF-30")
def test_axes_uses_the_same_client_ip(settings):
    settings.EDGE_SECRET = SECRET
    request = _request(HTTP_X_EDGE_SECRET=SECRET, HTTP_X_CLIENT_IP="203.0.113.9")
    assert axes_client_ip(request) == "203.0.113.9"


@pytest.mark.rnf("RNF-30")
def test_axes_is_configured_with_the_shared_resolver():
    from django.conf import settings as django_settings

    assert django_settings.AXES_CLIENT_IP_CALLABLE == "apps.api.net.axes_client_ip"


@pytest.mark.rnf("RNF-30")
def test_public_throttle_buckets_by_edge_ip(settings):
    settings.EDGE_SECRET = SECRET
    request = APIRequestFactory().get(
        "/", REMOTE_ADDR="198.51.100.7", HTTP_X_EDGE_SECRET=SECRET, HTTP_X_CLIENT_IP="203.0.113.9"
    )
    assert PublicIPThrottle().get_ident(request) == "203.0.113.9"


def _middleware():
    return EdgeSecretMiddleware(lambda request: HttpResponse("ok"))


@pytest.mark.rnf("RNF-30")
def test_middleware_is_a_no_op_when_no_secret_configured(settings):
    settings.EDGE_SECRET = ""
    assert _middleware()(_request()).status_code == 200


@pytest.mark.rnf("RNF-30")
def test_middleware_blocks_direct_access_when_secret_configured(settings):
    settings.EDGE_SECRET = SECRET
    response = _middleware()(_request())
    assert response.status_code == 403
    assert response["Content-Type"] == "application/problem+json"
    assert b"edge_forbidden" in response.content


@pytest.mark.rnf("RNF-30")
def test_middleware_blocks_wrong_secret(settings):
    settings.EDGE_SECRET = SECRET
    assert _middleware()(_request(HTTP_X_EDGE_SECRET="otro")).status_code == 403


@pytest.mark.rnf("RNF-30")
def test_middleware_allows_correct_secret(settings):
    settings.EDGE_SECRET = SECRET
    assert _middleware()(_request(HTTP_X_EDGE_SECRET=SECRET)).status_code == 200


@pytest.mark.rnf("RNF-30")
def test_middleware_exempts_the_liveness_probe(settings):
    settings.EDGE_SECRET = SECRET
    assert _middleware()(_request(path="/api/v1/health")).status_code == 200


@pytest.mark.rnf("RNF-30")
def test_prod_settings_reject_a_short_edge_secret(monkeypatch):
    import importlib

    for name in ("SECRET_KEY", "JWT_SIGNING_KEY", "DJANGO_FERNET_KEY"):
        monkeypatch.setenv(name, "x" * 50)
    monkeypatch.setenv("EDGE_SECRET", "corto")
    from django.core.exceptions import ImproperlyConfigured

    with pytest.raises(ImproperlyConfigured):
        importlib.reload(importlib.import_module("config.settings.prod"))
    monkeypatch.delenv("EDGE_SECRET")
    importlib.reload(importlib.import_module("config.settings.base"))
