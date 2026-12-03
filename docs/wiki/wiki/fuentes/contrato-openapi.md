---
title: "Contrato OpenAPI"
type: fuente
tags: [api, openapi, contrato, rest]
source: ["docs/api/openapi.yaml", "docs/api/openapi.generated.yaml", "backend/apps/api/urls.py"]
---

# Contrato OpenAPI

Fuentes:
- `docs/api/openapi.yaml`: contrato **oficial**. Es la fuente de `frontend/lib/types.d.ts`.
- `docs/api/openapi.generated.yaml`: salida **runtime** de drf-spectacular.

## Números

- **49 rutas** en el contrato oficial. Lista completa en [[sintesis/referencia-api]].
- Prefijo `/api/v1` (se antepone en runtime; el contrato oficial lo omite).

## Comandos asociados (Makefile)

| Target | Qué hace |
|---|---|
| `make fe-types` | Regenera `lib/types.d.ts`. |
| `make fe-types-check` | Detecta drift entre tipos y contrato. |
| `make api-export` | Exporta el schema runtime a `openapi.generated.yaml`. |
| `make api-diff` | Cambios peligrosos con oasdiff (`breaking`). Falla si hay errores de nivel `ERR`. |
| `make schema-validate` | Valida el schema con drf-spectacular (`--fail-on-warn`). |

## Hallazgos verificados

- **Endpoints de tema ausentes del contrato**: `/theme-settings`, `/public/theme-settings`
  y `/public/theme-settings/logo` existen en `backend/apps/api/urls.py`, pero no están
  en `openapi.yaml` ni en `openapi.generated.yaml`. Ver [[sintesis/inconsistencias-detectadas]].
- Las respuestas manuales (no generadas por DRF) no se describen completas; `api-diff`
  es un chequeo a nivel de esquema, no línea a línea.
- Las pruebas de contrato (`tests/api/test_contract_surface.py`) verifican paths y métodos.

## Relacionado
- [[sintesis/referencia-api]]
- [[fuentes/adr-indice]] — ADR-012 explica por qué REST.
