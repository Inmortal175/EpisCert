"""Tests for the RFC 7807 exception handler."""
from django.test import RequestFactory
from rest_framework.exceptions import NotFound, PermissionDenied, Throttled, ValidationError

from apps.api.exception_handler import problem_json_exception_handler
from apps.domain.exceptions import DomainError


def _request():
    return RequestFactory().get("/api/v1/x")


def test_domain_error_maps_to_problem_json():
    response = problem_json_exception_handler(
        DomainError("version_already_published"), {"request": _request()}
    )
    assert response.status_code == 409
    assert response.content_type == "application/problem+json"
    assert response.data["code"] == "version_already_published"
    assert response.data["detail"]
    assert "trace_id" in response.data
    assert response["X-Trace-Id"]


def test_domain_error_not_found_maps_to_404():
    response = problem_json_exception_handler(
        DomainError("not_found"), {"request": _request()}
    )
    assert response.status_code == 404


def test_validation_error_maps_to_400_with_errors():
    response = problem_json_exception_handler(
        ValidationError({"field": ["obligatorio"]}), {"request": _request()}
    )
    assert response.status_code == 400
    assert response.data["code"] == "validation_error"
    assert response.data["errors"][0]["field"] == "field"


def test_permission_denied_returns_403():
    response = problem_json_exception_handler(
        PermissionDenied(), {"request": _request()}
    )
    assert response.status_code == 403
    assert response.data["code"] == "forbidden"


def test_not_found_returns_404():
    response = problem_json_exception_handler(NotFound(), {"request": _request()})
    assert response.status_code == 404
    assert response.data["code"] == "not_found"


def test_throttled_returns_429():
    response = problem_json_exception_handler(Throttled(), {"request": _request()})
    assert response.status_code == 429
    assert response.data["code"] == "throttled"


def test_unexpected_exception_returns_500_problem_json():
    response = problem_json_exception_handler(
        RuntimeError("boom"), {"request": _request()}
    )
    assert response.status_code == 500
    assert response.data["code"] == "internal_error"
