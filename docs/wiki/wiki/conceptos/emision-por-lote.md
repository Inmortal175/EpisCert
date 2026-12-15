---
title: "Emisión de certificados por lote"
type: concepto
tags: [emision, issuance, lote, idempotencia, render]
source: ["docs/spec/02-use-cases.md", "docs/adr/ADR-008-sync-issuance-celery-phase2.md", "docs/adr/ADR-026-queue-and-verification-cache.md", "backend/apps/application/issuance/service.py", "backend/apps/application/issuance/snapshot.py", "backend/apps/application/enrollment/participant_service.py"]
---

# Emisión de certificados por lote

Emitir es convertir las inscripciones pendientes de una promoción (`Enrollment`) en
certificados PDF firmados digitalmente por QR. Lo hace `IssuanceService`
(`backend/apps/application/issuance/service.py`).

## Cuándo puede emitirse (guards de US-04)

1. El `Enrollment` está en `ready` (lo marca `POST /enrollments/{id}/mark-ready`).
2. Existe una `TemplateVersion` publicada y vigente para el `CertificateType`.
3. Hay al menos una `PersonEnrollment` en `pending`.

## Secuencia por cada inscripción pendiente

1. Si ya tiene `Certificate`, se omite (idempotencia, INV-06).
2. `SnapshotBuilder.build` arma el `data_snapshot` ([[conceptos/snapshot-congelado]]).
3. `RenderingService.render` dibuja el PDF con los `FieldPlacement` y `ParagraphFormat`, y compone los `ImagePlacement` ([[conceptos/renderizado-determinista]]).
4. Se calcula `pdf_sha256` y se guarda el PDF con `StorageAdapter` ([[conceptos/almacenamiento-de-archivos]]).
5. Se crea el `Certificate` con el snapshot y el hash.
6. Se genera el `VerificationToken` opaco ([[conceptos/token-qr-opaco]]).
7. Se genera el QR con la URL `/verify/{token}` y se inyecta en el placement de `AssetKind.QR` (ADR-016).
8. Se recalcula `pdf_sha256` con el PDF final.
9. La `PersonEnrollment` pasa a `issued` y se registra `AuditLog`.

Al terminar, el resultado es `BatchResult` con `{ issued, errors, skipped }`.
Si el lote no tiene errores, el `Enrollment` pasa a `issued`.

## Decisiones

- **Sincrónica o asíncrona por umbral** (ADR-008, ADR-026): `POST /enrollments/{id}/issue` llama a `IssuanceService.request_issue`. Con hasta `ISSUANCE_ASYNC_THRESHOLD` filas pendientes (100 por defecto) emite en la misma petición y responde `200`. Con más, pasa la promoción a `issuing`, encola la tarea Celery `issue_enrollment_batch` tras el commit y responde `202`. El `worker` de Compose es obligatorio.
- **Emisión asíncrona**: la tarea (`process_enrollment`) emite una transacción por fila, con bloqueo y nueva verificación, así que repetirla no duplica certificados. Los errores de una fila quedan en `error`; los de infraestructura (base de datos o storage caídos) se reintentan hasta 3 veces. El avance se lee en `GET /enrollments/{id}` (`status` y `counts`). Sobre una promoción en `issuing`, `POST /issue` reanuda el lote. La pantalla de emisión muestra el avance, consulta cada 3 s y ofrece "Reanudar" tras 2 minutos sin avance.
- **Cola en Cloudflare** (ADR-028): con `ISSUANCE_QUEUE=cloudflare` Django publica en Cloudflare Queues y un Worker (`frontend/workers/issuance-consumer.ts`) llama a `POST /api/v1/internal/issuance-jobs`. Cada llamada emite hasta `ISSUANCE_CHUNK_SIZE` filas y publica la siguiente (RN-09.18..RN-09.21).
- **Reintento** (RF-16): `POST /enrollments/{id}/person-enrollments/{person_enrollment_id}/retry` vuelve a intentar una inscripción en `error`. `ParticipantService.retry` gestiona el caso.
- **Regeneración** (iteración 22): el management command `rerender_certificates` regenera PDFs ya emitidos con el mismo snapshot.
- **Agregar después de emitir** (iteración 20): se pueden agregar personas a una promoción ya emitida. Las nuevas inscripciones quedan `pending` y se emiten al volver a ejecutar la emisión (flujo de iteración 20; detalle no verificado en esta pasada).

## Errores y estados

- Una inscripción con error queda en `error` con `error_message`; no aborta el lote.
- Una fila sin persona resuelta (`person` nulo) se conserva para trazabilidad (ADR-014). Cómo la interfaz la presenta no está verificado en esta pasada.
- Un certificado ya emitido no se vuelve a emitir: la regla es idempotente por inscripción.

## Dónde se ve en la interfaz
`/admin/enrollments/[id]/issue` (panel de emisión) y `/admin/enrollments/[id]`. Ver [[sintesis/mapa-frontend]].

## Relacionado
- [[sintesis/flujos-end-to-end]] · [[sintesis/maquinas-de-estado]] · [[entidades/certificate]] · [[entidades/person-enrollment]]
- [[fuentes/casos-de-uso]] (US-04) · [[fuentes/requisitos-funcionales]] (RF-09, RF-16)
