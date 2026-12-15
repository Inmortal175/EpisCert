---
name: testing
description: Prácticas recomendadas para escribir pruebas y mejorar la cobertura. Usalo al agregar pruebas, revisar cobertura o diseñar casos de prueba.
---

# Prácticas de testing

Stack: backend con `pytest`, `pytest-django`, `factory_boy` y `hypothesis`; frontend con Vitest (unit) y Playwright (E2E). Cobertura mínima backend 85%; frontend umbral 75% (RNF-43).

## Qué probar

- Cada regla de negocio tiene al menos una prueba de caso feliz y una de error.
- Invariantes (INV-NN): pruébalas contra la base real, con el constraint o trigger que las hace cumplir.
- Propiedades: para funciones puras (parsers, formateadores, coordenadas), usa `hypothesis` para explorar entradas.
- Endpoints: prueba el contrato (código, forma de la respuesta, RFC 7807) y la autorización (sin sesión → 401).

## Estructura

- `backend/tests/unit/`: lógica pura, sin base de datos.
- `backend/tests/integration/`: base real. No mockear el ORM.
- `backend/tests/api/`: endpoints.
- `backend/tests/architecture/`: reglas de capas.
- `frontend/tests/unit/`: espejo de `app/`, `components/`, `lib/`.
- `frontend/tests/e2e/`: flujos completos con Playwright.

## Buenas prácticas

- Nombre: `test_<action>_<condition>_<expected>`.
- Un concepto por prueba; aserciones específicas (`== "revoked"`, no `is not None`).
- Marcadores obligatorios para trazabilidad: `@pytest.mark.rf("RF-NN")`, `rnf`, `inv`.
- Aísla estado: el `conftest.py` ya limpia la caché de throttling entre pruebas. Usa `tmp_path` o `storage_tmp` para archivos.
- Frontend: consulta por rol y texto accesible (`getByRole`), no por clases CSS.
- Pruebas flaky son defectos: arréglalas o márcalas con motivo; no las ignores.

## Cobertura

- Backend: `make cov`. Frontend: `make fe-test-coverage`.
- Una cobertura alta con aserciones débiles no cuenta. Revisa qué ramas no fallan nunca si cambias el código.

## Ejecución (Docker)

- `make test-unit`, `make test-integration`, `make cov`, `make fe-test`, `make fe-e2e`.
