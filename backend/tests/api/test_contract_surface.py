"""Auditoría de la superficie de endpoints: contrato oficial vs runtime (T-095).

No compara esquemas (eso es `make api-diff`), sino el **conjunto de paths y
métodos** expuestos. Si un endpoint existe en el contrato pero no en el
backend (o al revés), el test falla y hay que decidir cuál debe existir.
"""
import re
from pathlib import Path

import pytest
import yaml
from django.urls import URLPattern, URLResolver, get_resolver

pytestmark = pytest.mark.django_db

PARAM_RE = re.compile(r"\(\?P<[^>]+>[^)]*\)")
PATH_CONVERTER_RE = re.compile(r"<[^>]+>")


def _find_openapi() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "docs" / "api" / "openapi.yaml"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("docs/api/openapi.yaml no encontrado")


def _normalize(pattern: str) -> str:
    path = str(pattern).replace("^", "").replace("$", "")
    path = PARAM_RE.sub("{}", path)
    path = PATH_CONVERTER_RE.sub("{}", path)
    path = path.replace("\\.", ".")
    return path.strip("/")


def _collect_runtime(resolver, prefix=""):
    paths: set[str] = set()
    for pattern in resolver.url_patterns:
        if isinstance(pattern, URLResolver):
            paths |= _collect_runtime(pattern, f"{prefix}{pattern.pattern}")
        elif isinstance(pattern, URLPattern):
            paths.add(f"{prefix}{pattern.pattern}")
    return paths


def _runtime_surface() -> set[str]:
    raw = _collect_runtime(get_resolver())
    surface = set()
    for path in raw:
        if "(?P<format>" in str(path):
            continue
        normalized = _normalize(path)
        if not normalized.startswith("api/v1"):
            continue
        relative = normalized[len("api/v1") :].strip("/")
        # `health` e `internal/*`: sonda e interfaz con el consumidor de la cola, no API pública.
        if relative in {"", "{}"} | {"schema", "docs", "health", "internal/issuance-jobs"}:
            continue
        surface.add(relative)
    return surface


def _official_surface() -> set[str]:
    spec = yaml.safe_load(_find_openapi().read_text(encoding="utf-8"))
    paths = set()
    for raw in spec["paths"]:
        normalized = raw.strip("/")
        paths.add(re.sub(r"\{[^}]+\}", "{}", normalized))
    return paths


def test_runtime_endpoints_match_official_contract():
    runtime = _runtime_surface()
    official = _official_surface()

    missing_in_runtime = sorted(official - runtime)
    missing_in_contract = sorted(runtime - official)

    assert not missing_in_runtime, (
        "Endpoints en el contrato oficial sin implementación runtime: "
        f"{missing_in_runtime}"
    )
    assert not missing_in_contract, (
        "Endpoints runtime ausentes del contrato oficial: "
        f"{missing_in_contract}"
    )
