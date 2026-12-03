---
title: "Configuración, despliegue y operación"
type: sintesis
tags: [configuracion, docker, compose, makefile, variables, operacion]
source: ["docker-compose.dev.yml", "Makefile", "README.md", "backend/config/settings/base.py", "backend/config/settings/test.py", "backend/config/settings/prod.py", ".env.example"]
---

# Configuración, despliegue y operación

Todo corre en contenedores. El host solo necesita Docker y Git. Los comandos se
ejecutan con los targets del `Makefile`, que llaman a `docker compose`.

## Servicios de Docker Compose (`docker-compose.dev.yml`)

| Servicio | Contenedor | Puerto | Función |
|---|---|---|---|
| `postgres` | `cert_postgres` | — | PostgreSQL 15. Volumen `pgdata`. |
| `redis` | `cert_redis` | — | Redis 7: caché de throttling y broker de Celery. |
| `backend` | `cert_backend` | 8000 | Django `runserver`. Monta `./backend` y `./docs` (solo lectura para las pruebas). |
| `frontend` | `cert_frontend` | 3000 | Next.js dev. Monta `./frontend` y `./docs` en `/docs` (solo lectura). |
| `worker` | `cert_worker` | — | Celery. **Perfil `celery`**: solo se activa con `--profile celery`. Fase 2 (ADR-008). |
| `mailhog` | — | 8025 (UI) | Captura de correos en desarrollo. |

Volúmenes: `pgdata`, `playwright-browsers`.

## Variables de entorno principales

| Variable | Por defecto (base.py) | Para qué |
|---|---|---|
| `SECRET_KEY` | `insecure-dev-key` | Firma de Django. **Debe definirse en producción** ([[sintesis/seguridad-y-privacidad]]). |
| `DEBUG` | `False` | Modo depuración. |
| `JWT_SIGNING_KEY` | igual que `SECRET_KEY` | Firma de JWT. |
| `DJANGO_FERNET_KEY` | clave de desarrollo | Cifrado de credenciales SMTP ([[conceptos/cifrado-de-credenciales]]). |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Broker de Celery. |
| `CELERY_TASK_ALWAYS_EAGER` | `False` | Ejecuta tareas en línea (pruebas). |
| `RATE_LIMIT_VERIFY_PER_IP` | `60/min` | [[conceptos/anti-enumeracion-y-rate-limit]] |
| `RATE_LIMIT_VERIFY_PER_DNI` | `10/min` | [[conceptos/anti-enumeracion-y-rate-limit]] |
| `AXES_ENABLED`, `AXES_FAILURE_LIMIT` | `True`, `5` | [[conceptos/autenticacion-jwt]] |
| `STORAGE_BACKEND`, `STORAGE_ROOT` | `filesystem`, `backend/media` | [[conceptos/almacenamiento-de-archivos]] |
| `EMAIL_RATE_LIMIT_PER_MIN`, `EMAIL_RATE_LIMIT_PER_DAY` | `30`, `500` | [[conceptos/envio-de-email]] |
| `BACKEND_URL`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_BASE_URL` | ver Compose | [[conceptos/same-origin-proxy]] |

Settings por entorno: `base.py` (común), `dev.py`, `test.py` (throttling bajo, Celery
eager, storage temporal) y `prod.py` (`DEBUG = False`, cookies `Secure`, SSL redirect,
HSTS de 6 meses, `no-referrer`).

Plantilla de variables: `.env.example`. El archivo `.env` real no se documenta aquí.

## Comandos (Makefile)

| Grupo | Target | Qué hace |
|---|---|---|
| Stack | `make up`, `make down`, `make restart`, `make logs`, `make ps`, `make clean` | Levantar, bajar, reiniciar, ver logs, limpiar volúmenes. |
| Backend | `make test`, `make test-unit`, `make test-integration`, `make cov` | Pruebas y cobertura. |
| Backend | `make migrate`, `make makemigrations`, `make shell`, `make dbshell` | Base de datos. |
| Calidad | `make lint`, `make fmt`, `make lint-imports`, `make verify` | Ruff, reglas de capas, trazabilidad. |
| API | `make schema-validate`, `make api-export`, `make api-diff` | Contrato OpenAPI. |
| Frontend | `make fe-dev`, `make fe-restart`, `make fe-shell`, `make fe-build` | Desarrollo y build. |
| Frontend | `make fe-test`, `make fe-test-coverage`, `make fe-e2e`, `make fe-lint`, `make fe-typecheck`, `make fe-types`, `make fe-types-check` | Pruebas, lint, tipos. |
| Datos | `make e2e-db-reset` | Reinicia la base para pruebas E2E. |

Tras cualquier cambio en el frontend hay que reiniciar el contenedor (`make fe-restart`)
y recargar con Ctrl+F5. Next dev sirve el bundle anterior si no se reinicia (commit `80abb76`).

## Operación

- **Admin sembrado para dev/E2E**: `admin` (el usuario y su contraseña están en el README y en `make fe-e2e`).
- **Regenerar PDFs** tras cambiar el render: `python manage.py rerender_certificates` ([[conceptos/emision-por-lote]]).
- **Logs**: `make logs`.
- **Respaldo y recuperación** (RNF-19): operación fuera del código; no documentada en el repositorio.

## Relacionado
- [[fuentes/readme-agents-y-mejoras]] · [[sintesis/mapa-backend]] · [[sintesis/estado-del-proyecto]]
