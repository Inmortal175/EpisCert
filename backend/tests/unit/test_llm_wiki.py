"""Integridad y cobertura de la wiki de la aplicación (RNF-45).

Pruebas de sistema de archivos puras: no usan base de datos. La cobertura de
rutas del frontend vive en `frontend/tests/unit/wiki/routes.test.ts`, porque el
contenedor del backend no monta `frontend/`.
"""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.rnf("RNF-45")


def _find_docs_dir() -> Path:
    for base in Path(__file__).resolve().parents:
        if (base / "docs" / "spec" / "03-requirements.md").is_file():
            return base / "docs"
    raise FileNotFoundError("no se encontró docs/spec/03-requirements.md")


DOCS = _find_docs_dir()
BACKEND = DOCS.parent / "backend" if (DOCS.parent / "backend").is_dir() else DOCS.parent
WIKI = DOCS / "wiki"
PAGES = WIKI / "wiki"

ABSTRACT_MODELS = {"UUIDModel", "TimeStampedModel", "PlacementBoundsMixin"}
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
REQUIREMENT_ID = re.compile(r"^###\s+((?:RF|RNF)-\d+)\b", re.MULTILINE)
INVARIANT_ID = re.compile(r"^##\s+(INV-\d+)\b", re.MULTILINE)
OPENAPI_PATH = re.compile(r"^  (/\S*):\s*$", re.MULTILINE)
MODEL_CLASS = re.compile(
    r"^class (\w+)\((?:UUIDModel|TimeStampedModel|PlacementBoundsMixin|models\.Model)",
    re.MULTILINE,
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _wiki_pages() -> list[Path]:
    return sorted(PAGES.rglob("*.md"))


def _pages_text() -> str:
    return "\n".join(_read(page) for page in _wiki_pages())


def _missing_ids(ids: set[str], text: str) -> list[str]:
    return sorted(i for i in ids if not re.search(rf"\b{re.escape(i)}\b", text))


def _kebab(class_name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "-", class_name).lower()


def test_wiki_root_when_built_has_schema_index_and_log():
    for name in ("CLAUDE.md", "index.md", "log.md"):
        assert (WIKI / name).is_file(), f"falta docs/wiki/{name}"
    assert re.search(r"^## \[\d{4}-\d{2}-\d{2}\] ", _read(WIKI / "log.md"), re.MULTILINE)


def test_pages_when_built_have_frontmatter_with_title_and_type():
    pages = _wiki_pages()
    assert pages, "la wiki no tiene páginas"
    sin_frontmatter = []
    for page in pages:
        match = FRONTMATTER.match(_read(page))
        if not match or "title:" not in match.group(1) or "type:" not in match.group(1):
            sin_frontmatter.append(page.relative_to(WIKI).as_posix())
    assert not sin_frontmatter, f"páginas sin frontmatter title/type: {sin_frontmatter}"


def test_wikilinks_when_built_resolve_to_existing_pages():
    rotos = []
    for doc in [WIKI / "index.md", *_wiki_pages()]:
        for target in WIKILINK.findall(_read(doc)):
            if not (PAGES / f"{target.strip()}.md").is_file():
                rotos.append(f"{doc.relative_to(WIKI).as_posix()} -> [[{target}]]")
    assert not rotos, f"wikilinks rotos: {rotos}"


def test_index_when_built_lists_every_page():
    enlazadas = {t.strip() for t in WIKILINK.findall(_read(WIKI / "index.md"))}
    esperadas = {p.relative_to(PAGES).with_suffix("").as_posix() for p in _wiki_pages()}
    sin_indice = sorted(esperadas - enlazadas)
    assert not sin_indice, f"páginas no listadas en index.md: {sin_indice}"


def test_requirements_when_built_are_referenced_in_wiki():
    spec = _read(DOCS / "spec" / "03-requirements.md")
    ids = set(REQUIREMENT_ID.findall(spec))
    # RF-24 no está declarado en la spec (ver sintesis/inconsistencias-detectadas): 23 + 1 + 45 = 69.
    assert len(ids) == 69, f"se esperaban RF-01..23, RF-25 y RNF-01..45, hay {len(ids)}"
    faltantes = _missing_ids(ids, _pages_text())
    assert not faltantes, f"RF/RNF sin mención en la wiki: {faltantes}"


def test_invariants_when_built_are_referenced_in_wiki():
    ids = set(INVARIANT_ID.findall(_read(DOCS / "spec" / "01-invariants.md")))
    assert len(ids) == 12, f"se esperaban INV-01..INV-12, hay {len(ids)}"
    faltantes = _missing_ids(ids, _pages_text())
    assert not faltantes, f"INV sin mención en la wiki: {faltantes}"


def test_adrs_when_built_are_referenced_in_wiki():
    ids = {p.stem[:7] for p in (DOCS / "adr").glob("ADR-*.md")}
    assert len(ids) == 25, f"se esperaban 25 ADR, hay {len(ids)}"
    faltantes = _missing_ids(ids, _pages_text())
    assert not faltantes, f"ADR sin mención en la wiki: {faltantes}"


def test_openapi_endpoints_when_built_are_documented_in_backticks():
    paths = set(OPENAPI_PATH.findall(_read(DOCS / "api" / "openapi.yaml")))
    assert paths, "openapi.yaml no define endpoints"
    text = _pages_text()
    sin_documentar = sorted(p for p in paths if f"`{p}`" not in text)
    assert not sin_documentar, f"endpoints sin documentar en la wiki: {sin_documentar}"


def test_persistence_models_when_built_have_entity_page():
    models_dir = BACKEND / "apps" / "persistence" / "models"
    names = {
        name
        for file in models_dir.glob("*.py")
        for name in MODEL_CLASS.findall(_read(file))
        if name not in ABSTRACT_MODELS
    }
    assert len(names) == 21, f"se esperaban 21 modelos ORM, hay {len(names)}"
    sin_pagina = []
    for name in sorted(names):
        page = PAGES / "entidades" / f"{_kebab(name)}.md"
        if not page.is_file() or f"`{name}`" not in _read(page):
            sin_pagina.append(name)
    assert not sin_pagina, f"modelos sin página de entidad: {sin_pagina}"
