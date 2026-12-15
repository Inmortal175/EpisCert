"""Diagnóstico temporal del despliegue en Cloudflare (T-293): el 500 puede nombrar su causa."""

import pytest
from rest_framework.test import APIRequestFactory

from apps.api.exception_handler import problem_json_exception_handler

pytestmark = pytest.mark.rnf("RNF-47")


def _unhandled(monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("DIAGNOSTIC_ERRORS", raising=False)
    else:
        monkeypatch.setenv("DIAGNOSTIC_ERRORS", flag)
    request = APIRequestFactory().get("/api/v1/public/theme-settings")
    return problem_json_exception_handler(RuntimeError("fallo\nla consulta"), {"request": request})


def test_unhandled_error_hides_its_cause_by_default(monkeypatch):
    response = _unhandled(monkeypatch, None)

    assert response.status_code == 500
    assert "X-Diagnostic-Error" not in response


def test_unhandled_error_names_its_cause_when_diagnostics_are_on(monkeypatch):
    response = _unhandled(monkeypatch, "1")

    assert response["X-Diagnostic-Error"] == "builtins.RuntimeError: fallo la consulta"
