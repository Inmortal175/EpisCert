---
title: "Mapa del backend"
type: sintesis
tags: [backend, django, modulos, servicios, mapa]
source: ["backend/apps/", "backend/config/", "docs/diagrams/component.puml", "backend/.importlinter"]
---

# Mapa del backend

Backend en Django 5 + DRF, bajo `backend/`. El código de negocio está en `backend/apps/`,
organizado en las cinco capas de [[conceptos/arquitectura-en-capas]]. La configuración
está en `backend/config/` (settings `base`, `dev`, `test`, `prod`; `urls.py` raíz).

## Capas y módulos

### domain (núcleo puro)

| Módulo | Contenido |
|---|---|
| `rendering/` | `RenderingService`, composers (`reportlab_composer`, `overlay_composer`), renderers (texto, fecha, número), `paragraph_formatter`, `font_whitelist`, `qr_injector`. Ver [[conceptos/renderizado-determinista]]. |
| `validation/` | `PlacementValidator` (`validate_bounds`, `validate_coherence`). Ver [[conceptos/coordenadas-relativas]]. |
| `qr/` | `token.py` (token opaco), `generator.py` (`QrGenerator`). Ver [[conceptos/token-qr-opaco]]. |
| `repositories/` | Puertos de repositorio (interfaces): certificate, enrollment, person, template, template_version, verification_token, audit_log, email_log, unit_of_work… |
| `storage/` | Puerto `StorageAdapter`. Ver [[conceptos/almacenamiento-de-archivos]]. |
| `email/` | Puerto `EmailSender`. |
| `crypto/` | `fernet.py`. Ver [[conceptos/cifrado-de-credenciales]]. |
| `exceptions.py` | `DomainError(code=...)`. Ver [[conceptos/errores-rfc-7807]]. |
| `ids.py` | Generación de IDs sin depender de Django. Ver [[conceptos/identificadores-uuid-v7]]. |

### application (casos de uso)

| Servicio | Responsabilidad | Página |
|---|---|---|
| `issuance/service.py` `IssuanceService` (`issue`, `issue_batch`) | Emisión por lote, idempotente. | [[conceptos/emision-por-lote]] |
| `issuance/snapshot.py` `SnapshotBuilder` (`build`, `validate`) | Construye y valida el snapshot. | [[conceptos/snapshot-congelado]] |
| `issuance/batch.py` `BatchResult` | Resultado `{issued, errors, skipped}`. | [[conceptos/emision-por-lote]] |
| `excel_ingestion/` `ExcelIngestionService` (`build_template`), `parser`, `resolver` (`PersonResolver`), `report`, `template` | Carga de Excel y plantilla de descarga. | [[conceptos/carga-de-participantes-excel]] |
| `enrollment/service.py` `EnrollmentService` (`update`, `mark_ready`) | Promociones y su estado. | [[entidades/enrollment]] |
| `enrollment/participant_service.py` `ParticipantService` (`update_person`, `update_row_data`, `retry`) | Participantes e inscripciones. | [[conceptos/carga-de-participantes-excel]] |
| `template_version/service.py` `TemplateVersionService` (`create_version`, `publish`, `activate`, `preview`) | Versionado y publicación. | [[conceptos/versionado-de-plantillas]] |
| `certificate_type/service.py` `CertificateTypeService` (`create`) | Alta de tipos y código. | [[conceptos/codigos-autogenerados]] |
| `revocation/service.py` `RevocationService` (`revoke`) | Revocación. | [[conceptos/revocacion]] |
| `verification/service.py` `VerificationService` + `dto.py` | Verificación por DNI y token, DTOs de salida. | [[conceptos/verificacion-publica]] |
| `email_sending/service.py` `EmailSendingService` (`send_batch`) | Envío por lote y `EmailBatchResult`. | [[conceptos/envio-de-email]] |
| `registry.py` | Registro de servicios de la capa application (no revisado en detalle). | — |

### persistence (ORM)

- `models/`: 20 modelos y los enums (`enums.py`). Ver [[sintesis/modelo-de-datos]].
- `repositories/`: implementaciones de los puertos de domain.
- `migrations/`: `0001_initial` a `0013_themesettings`. Los triggers de INV-01 y INV-09 están en `0002_invariants_triggers`.

### api (entrada HTTP)

- `urls.py`: router DRF para `certificate-types`, `assets`, `enrollments`, `persons`, `templates`, `template-versions`, `certificates`, `audit-logs`, `email-logs`, y rutas explícitas de auth, email, tema y público.
- `views/`: una vista por recurso (`asset`, `audit`, `auth`, `certificate`, `certificate_type`, `email_log`, `email_settings`, `enrollment`, `person`, `public`, `template`, `theme_settings`).
- `serializers/`: un serializer por recurso. El público se arma campo por campo.
- `authentication.py` (JWT en cookies), `axes.py` (bloqueo), `throttling.py` (rate limit), `exception_handler.py` (RFC 7807), `pagination.py`, `image_validation.py`, `net.py`, `schema.py`.
- `management/commands/rerender_certificates.py`: regenera PDFs desde su snapshot.

### infrastructure (adaptadores externos)

| Adaptador | Ubicación |
|---|---|
| Storage local | `storage/filesystem.py` (`LocalFilesystemStorage`). S3: no implementado. |
| Email | `email/smtp.py` (`build_smtp_connection`), `email/gmail_sender.py` (`GmailSmtpSender`), `email/config.py` (`DjangoEmailConfigProvider`). |
| Crypto | `crypto/fernet.py`. |
| Celery | `celery/__init__.py` (fase 2). |
| QR imagen y rate limiter | `qr_image/`, `rate_limiter/` (paquetes presentes; su contenido no se revisó en esta pasada). |

## Pruebas por capa

`backend/tests/`: `unit/` (lógica pura), `integration/` (base de datos real, sin mocks),
`api/` (endpoints), `architecture/` (reglas de capas), `e2e/` (scripts de datos de
demostración). Ver [[sintesis/configuracion-y-operacion]].

## Relacionado
- [[sintesis/referencia-api]] · [[sintesis/flujos-end-to-end]] · [[sintesis/maquinas-de-estado]]
