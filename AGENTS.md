# Convenciones del Proyecto

## Idioma
- Código (clases, variables, tablas, columnas, tests): **inglés**.
- Mensajes de UI, errores de dominio, docs: **español latinoamericano**.
- Términos técnicos (snapshot, placement, render): se mantienen en inglés.

## Metodología
- **SDD + TDD obligatorio**. Ningún código de producción sin:
  1. Spec en `docs/spec/`.
  2. Test rojo en `backend/tests/` (o `frontend/tests/` si es UI).
  3. Implementación mínima para pasar el test.
  4. Refactor.
- Ciclo Red → Green → Refactor. Nunca al revés.
- **Recordatorio permanente del agente:** toda funcionalidad (backend o
  frontend) se documenta y prueba en ese orden, y cada iteración se registra
  en `docs/spec/05-backlog.md`, `docs/traceability/matrix.md` y
  `docs/traceability/iterations.md`. No hay "vibecoding".

## Arquitectura

Clean Architecture con regla de dependencia hacia adentro:

```
infrastructure  ←  lo más externo (Django, DRF, Celery, adapters)
     ↓
api             ←  adaptador de entrada (HTTP)
persistence     ←  adaptador de salida (ORM, repositorios)
     ↓
application     ←  casos de uso (servicios)
     ↓
domain          ←  núcleo puro (reglas de negocio, sin dependencias externas)
```

### Reglas duras
- `apps.domain` NO importa: django, rest_framework, celery,
  apps.persistence, apps.infrastructure, apps.api, apps.application.
- `apps.application` NO importa Django models directamente. Usa
  interfaces de repositorio.
- `apps.persistence` implementa las interfaces definidas en domain.
  Es el ÚNICO lugar donde vive el ORM de Django.
- `apps.api` orquesta: valida request, llama a application,
  serializa response.

### Verificación
`lint-imports` corre en CI y bloquea merges que rompan las capas.

## Stack
- Backend: Django 5 + DRF + drf-spectacular + PostgreSQL 15 + Redis 7.
- Frontend: Next.js 15 (App Router) + TypeScript + Tailwind + react-konva.
- Worker: Celery (fase 2).
- Storage: `StorageAdapter` (filesystem en dev, S3 en prod).

## Tests
- `pytest` + `pytest-django` + `factory_boy` + `hypothesis`.
- Cobertura mínima: 85%.
- Markers: `@pytest.mark.rf("RF-09")`, `@pytest.mark.rnf("RNF-03")`, `@pytest.mark.inv("INV-06")`.
- Nombres: `test_<action>_<condition>_<expected>`.

## Errores
- Formato RFC 7807 (`application/problem+json`).
- Errores de dominio: `DomainError(code="enrollment_not_ready")`.
- Nunca exponer stack traces al cliente.

## Commits
- Conventional Commits: `feat(issuance): add idempotent batch issue`.
- Un commit por ciclo TDD completo (spec + test + impl).
- Nunca commitear con tests rojos (salvo el commit inicial de tests).

## Prohibido
- `print()` para debug (usar `logging`).
- Secretos hardcodeados.
- `except Exception:` sin log.
- `# type: ignore` sin justificación.
- Código sin test.
- Mockear la base de datos en tests de integración.

## Ejecución — TODO en Docker

Este proyecto corre 100% en contenedores. El host solo tiene Docker + Git.

### Prohibido en el host
- `pip install`, `npm install`, `yarn add`
- `python`, `python3`, `pytest`, `ruff`, `mypy`, `black`
- `node`, `npm`, `npx`, `pnpm`
- Cualquier virtualenv global del host

### Cómo ejecutar cosas
- Tests:              `make test`
- Tests unitarios:    `make test-unit`
- Tests integración:  `make test-integration`
- Migraciones:        `make migrate`
- Crear migración:    `make makemigrations`
- Shell Django:       `make shell`
- Lint:               `make lint`
- Formatear:          `make fmt`
- Cobertura:          `make cov`
- Levantar stack:     `make up`
- Bajar stack:        `make down`
- Limpiar volúmenes:  `make clean`
- Frontend (dev):     `make fe-dev`  ·  reiniciar: `make fe-restart`
- Tests frontend:     `make fe-test`  ·  cobertura: `make fe-test-coverage`
- Lint frontend:      `make fe-lint`
- Typecheck frontend: `make fe-typecheck`

> **Recordatorio permanente (frontend):** tras CUALQUIER cambio en el frontend,
> ejecutar `make fe-restart` (o `docker compose restart frontend`) y recargar
> con **Ctrl+F5**. Next dev sirve el bundle/manifiesto anterior y los cambios no
> se ven hasta reiniciar (gotcha documentado en el commit `80abb76`). No olvidar
> esto al terminar cambios de UI.


### Regla para el agente
Si un comando no está en el Makefile, primero pregunta al usuario
cómo ejecutarlo. NUNCA lo ejecutes directamente en el host.