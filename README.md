# Sistema de Generación de Certificados

Sistema para diseñar plantillas, emitir certificados verificables (QR/DNI),
revocarlos y enviarlos por email. Proyecto **single-tenant** con un único rol
(Administrador) y verificación pública anónima.

## Stack

- **Backend:** Django 5 + DRF + drf-spectacular + PostgreSQL 15 + Redis 7 + Celery.
- **Frontend:** Next.js 15 (App Router) + TypeScript + Tailwind v4 + shadcn/ui +
  react-konva (editor) + pdfjs-dist (visor).
- **Infra dev:** Docker Compose. Todo corre en contenedores.

## Arquitectura

Clean Architecture con dependencias hacia adentro (ADR-013):

```
infrastructure  ←  Django, DRF, Celery, adapters (storage, email, crypto)
     ↓
api             ←  entrada HTTP (views, serializers, RFC 7807)
persistence     ←  ORM Django + repositorios (único lugar con modelos)
     ↓
application     ←  casos de uso (no importa Django; usa puertos/registry)
     ↓
domain          ←  núcleo puro (reglas, validación, QR, rendimiento)
```

`lint-imports` (import-linter) bloquea merges que rompan las capas.

## Requisitos

- Docker + Docker Compose.
- (Opcional) `make`.

El host **no** ejecuta Python/Node: todo pasa por contenedores.

## Cómo levantar

```bash
make up        # postgres, redis, backend, mailhog  (http://localhost:8000)
make fe-dev    # backend + frontend                 (http://localhost:3000)
```

- API docs (Swagger): `http://localhost:8000/api/v1/docs/`
- Admin sembrado para dev/E2E: usuario `admin` / contraseña `admin123`
  (se crea con `make fe-e2e`).

Bajar el stack: `make down` · Limpiar volúmenes: `make clean`.

### Solución de problemas

- **`/verify` o `/admin/settings/email` (o cualquier ruta nueva) dan 500**
  mientras el resto responde: el dev server de Next cacheó el manifiesto de
  rutas. Reinícialo: `make fe-restart` (o `docker compose restart frontend`).
  Ocurre al agregar carpetas de rutas nuevas con el contenedor ya en marcha.
- **`connect ECONNREFUSED ... :8000`** en logs del frontend: el backend estaba
  reiniciándose; espera a que `cert_backend` esté `Up`.

## Cómo testear

```bash
# Backend
make test              # toda la suite (pytest)
make test-unit         # tests unitarios
make test-integration  # tests de integración
make cov               # cobertura

# Frontend
make fe-test           # unit (vitest)
make fe-e2e            # E2E (Playwright)
make fe-test-coverage  # cobertura

# Calidad
make lint              # ruff (backend)
make fmt               # ruff format
  make lint-imports      # reglas de arquitectura
  make verify            # trazabilidad spec ↔ tests (matriz)
  make schema-validate   # OpenAPI (drf-spectacular)
  make api-export        # exporta el schema runtime (openapi.generated.yaml)
  make api-diff          # diferencias peligrosas oficial vs runtime (oasdiff)
  make fe-lint           # eslint
make fe-typecheck      # tsc --noEmit
make fe-types-check    # drift de types.d.ts
```

`make help` lista todos los targets.

## Estructura

```
backend/            Django (apps/{domain,application,persistence,api,infrastructure})
frontend/           Next.js (app/, components/, lib/)
docs/
  spec/             requisitos (RF/RNF), casos de uso, invariantes, backlog
  adr/              decisiones de arquitectura (ADR-001..021)
  api/              contrato OpenAPI (openapi.yaml)
  diagrams/         diagramas (E-R, actividad, secuencia)
  traceability/     iteraciones y matriz de trazabilidad
  compliance/       mapeo ISO 27001
```

## Documentación

- Requisitos y reglas: [`docs/spec/`](docs/spec/)
- Decisiones de arquitectura: [`docs/adr/`](docs/adr/)
- Contrato de API: [`docs/api/openapi.yaml`](docs/api/openapi.yaml)
- Diagramas: [`docs/diagrams/`](docs/diagrams/)
- Trazabilidad e iteraciones: [`docs/traceability/`](docs/traceability/)
  (matriz requisito ↔ evidencia en `matrix.md`, validada por `make verify`).
- Deuda técnica y tareas: [`docs/spec/05-backlog.md`](docs/spec/05-backlog.md)

## Estado del proyecto

- **Tests:** backend 335 · frontend unit 222 · E2E 29.
- **Cobertura:** backend `apps/` 92% (RNF-13) · frontend 87% (RNF-43, umbral 75%).
- **21 ADRs**, RF/RNF/INV/US trazados en `docs/spec/` y `docs/traceability/`.
- Clean Architecture forzada por `lint-imports`; ISO 27001 mapeado en
  `docs/compliance/`.

## Contrato de API

`docs/api/openapi.yaml` es el contrato **oficial** (fuente de `lib/types.d.ts`);
`docs/api/openapi.generated.yaml` es la salida **runtime** de drf-spectacular.

- Regenerar tipos: `make fe-types` (verificar drift: `make fe-types-check`).
- Regenerar contrato runtime: `make api-export`.
- Detectar cambios peligrosos: `make api-diff` (oasdiff `breaking`, prefijo
  `/api/v1` recortado). Falla con código ≠ 0 si hay errores de nivel `ERR`.

## Convenciones

- Código (clases, variables, tablas, tests) en **inglés**; UI/errores/docs en
  **español latinoamericano**.
- Metodología **SDD + TDD** (spec → test rojo → implementación → refactor).
- Errores de API en **RFC 7807** (`application/problem+json`).
- Commits **Conventional Commits**.

Ver [`AGENTS.md`](AGENTS.md) para las reglas completas de contribución.
