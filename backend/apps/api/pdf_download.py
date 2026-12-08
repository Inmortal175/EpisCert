"""Conditional PDF download response (RF-15, RN-15.6, ADR-026).

The PDF hash is a strong ETag. A matching `If-None-Match` answers 304 without
reading the storage; otherwise the bytes are read and served. `no-cache`
forces the browser to revalidate, so every request still reaches the view
(token validation, `scan_count` and audit stay per request).
"""
from django.http import HttpResponse, HttpResponseNotModified

from apps.application.registry import get_repository

CACHE_CONTROL = "private, no-cache"


def _etag(pdf_sha256: str) -> str:
    return f'"{pdf_sha256}"'


def _opaque(tag: str) -> str:
    """Weak comparison (RFC 9110 §13.1.2): `W/"x"` matches `"x"`."""
    tag = tag.strip()
    return tag[2:] if tag.startswith("W/") else tag


def _matches(if_none_match: str, etag: str) -> bool:
    candidates = {_opaque(value) for value in if_none_match.split(",")}
    return etag in candidates or "*" in candidates


def pdf_download_response(request, *, pdf_uri: str, pdf_sha256: str, filename: str):
    etag = _etag(pdf_sha256) if pdf_sha256 else ""
    if etag and _matches(request.META.get("HTTP_IF_NONE_MATCH", ""), etag):
        response = HttpResponseNotModified()
    else:
        data = get_repository("storage").get(pdf_uri)
        response = HttpResponse(data, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
    if etag:
        response["ETag"] = etag
    response["Cache-Control"] = CACHE_CONTROL
    return response
