---
title: "Inconsistencias detectadas"
type: sintesis
tags: [inconsistencias, discrepancias, deuda, lint, hallazgos]
source: ["docs/adr/ADR-010-jwt-policy.md", "backend/config/settings/base.py", "docs/api/openapi.yaml", "backend/apps/api/urls.py", "docs/adr/ADR-024-branding-configuration-strategy.md", "docs/spec/05-backlog.md", "docs/spec/00-glossary.md"]
---

# Inconsistencias detectadas

Contradicciones entre fuentes, o entre una fuente y el código, encontradas al documentar.
Cada una tiene la evidencia verificada. Ninguna se corrigió en esta pasada: son hallazgos
para decidir. La wiki registra lo que el código hace hoy.

## Abiertas

### 1. Duración del access token (ADR-010 vs. configuración)

- **ADR-010** (sección Expiración): access token de **15 min**.
- **`backend/config/settings/base.py`**: `ACCESS_TOKEN_LIFETIME = timedelta(minutes=30)`.
- **Impacto**: la ventana de exposición de un token robado es el doble de la que decidió el ADR.
- **Decisión pendiente**: cambiar la configuración a 15 min o actualizar el ADR a 30 min.
- Páginas afectadas: [[conceptos/autenticacion-jwt]], [[fuentes/adr-indice]].

### 2. Identificadores referenciados y no declarados

- **RF-24**, **INV-13** y **US-11** aparecen en `ADR-024`, en `docs/spec/05-backlog.md` (por ejemplo T-202 y T-210 a T-212) y en `docs/traceability/iterations.md`.
- **Ninguno está declarado** en `03-requirements.md`, `01-invariants.md` ni `02-use-cases.md`.
- **Impacto**: `make verify` no detecta el problema, porque solo compara los IDs declarados con la matriz. La trazabilidad del branding queda sin requisito formal.
- **Decisión pendiente**: declarar RF-24, INV-13 y US-11 en la spec (con su fila en la matriz) o renombrar las referencias.
- Páginas afectadas: [[conceptos/branding-y-tema]], [[fuentes/requisitos-funcionales]], [[fuentes/invariantes]].

### 3. Endpoints de tema fuera del contrato OpenAPI

- `/theme-settings`, `/public/theme-settings` y `/public/theme-settings/logo` existen en `backend/apps/api/urls.py`.
- No aparecen en `docs/api/openapi.yaml` ni en `openapi.generated.yaml`.
- **Impacto**: el frontend no puede generar sus tipos desde el contrato, y `make api-diff` no los vigila.
- Páginas afectadas: [[fuentes/contrato-openapi]], [[sintesis/referencia-api]].

### 4. Valores por defecto inseguros en producción

- `base.py` define `SECRET_KEY = "insecure-dev-key"` y `DEV_DEFAULT_FERNET_KEY` como respaldo.
- `prod.py` define `DEBUG = False` y cookies seguras, pero no verifica que las variables estén definidas.
- **Impacto**: un despliegue sin variables usaría claves públicas.
- Páginas afectadas: [[conceptos/cifrado-de-credenciales]], [[sintesis/seguridad-y-privacidad]].

### 5. Inmutabilidad de AuditLog sin verificar

- El **glosario** define `AuditLog` como "registro inmutable".
- La spec no tiene un invariante numerado para ello. Solo existe el trigger de `EmailLog` (INV-10) y de placements publicados (INV-01).
- **Pendiente**: confirmar si `audit_log` tiene protección en base de datos; si no, decidir si se agrega.
- Páginas afectadas: [[conceptos/auditoria]], [[entidades/audit-log]].

## Riesgos de implementación (no contradicciones)

- **ADR-006** prevé S3 en producción. El código solo tiene `LocalFilesystemStorage`. ([[conceptos/almacenamiento-de-archivos]])
- **ADR-010** describe blacklist en logout y revocación de refresh tokens por cambio de contraseña. No se verificaron en esta pasada. ([[conceptos/autenticacion-jwt]])

## Consistente (revisado y sin discrepancia)

- **ADR-008** dice que Celery es fase 2. En Compose, el servicio `worker` tiene el perfil `celery`, así que no corre por defecto. Coherente.
- **ADR-009** dice cookies `httpOnly`. `backend/apps/api/authentication.py` y `views/auth.py` las usan. Coherente.
- **ADR-011** fija 60/min por IP y 10/min por DNI. Coinciden con `base.py`. Coherente.
- **ADR-022** fija el `active_version` como puntero. El modelo `CertificateType` lo tiene. Coherente.
- **Matriz**: el único `gap` declarado es RNF-36, y se documenta como tal. Coherente.

## Cómo se resuelve una inconsistencia

1. Decidir qué fuente manda (spec, ADR o código) con el equipo.
2. Corregir la fuente que está mal, con su prueba primero (SDD + TDD).
3. Actualizar esta página y registrar la decisión en `docs/wiki/log.md`.

## Relacionado
- [[sintesis/estado-del-proyecto]] · [[conceptos/sdd-tdd-y-trazabilidad]]
