"""Resolución de IP de cliente tras proxies (RNF-30, anti-spoofing)."""
import importlib

import pytest
from django.test import RequestFactory

from apps.api.net import client_ip


def _request(remote_addr: str, xff: str | None = None):
    headers = {"REMOTE_ADDR": remote_addr}
    if xff is not None:
        headers["HTTP_X_FORWARDED_FOR"] = xff
    return RequestFactory().get("/", **headers)


@pytest.mark.rnf("RNF-30")
def test_base_settings_default_trusts_no_proxy_when_env_missing(monkeypatch):
    monkeypatch.delenv("NUM_PROXIES", raising=False)
    base = importlib.reload(importlib.import_module("config.settings.base"))
    assert base.NUM_PROXIES == 0


@pytest.mark.rnf("RNF-30")
def test_client_ip_ignores_forwarded_for_when_no_proxies_configured(settings):
    settings.NUM_PROXIES = 0
    request = _request("172.18.0.5", xff="203.0.113.9")
    assert client_ip(request) == "172.18.0.5"


@pytest.mark.rnf("RNF-30")
def test_client_ip_discards_spoofed_prefix_with_two_trusted_proxies(settings):
    settings.NUM_PROXIES = 2
    # El cliente envió un XFF falso; el edge y el nginx de la app añadieron sus IP.
    request = _request("172.18.0.7", xff="10.6.6.6, 203.0.113.9, 172.18.0.3")
    assert client_ip(request) == "203.0.113.9"
