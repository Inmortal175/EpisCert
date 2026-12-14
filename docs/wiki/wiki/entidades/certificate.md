---
title: "Certificate (Certificado emitido)"
type: entidad
tags: [entidad, modelo, certificado, emision, snapshot, estado-derivado]
source: ["backend/apps/persistence/models/certificate.py", "docs/spec/00-glossary.md", "docs/spec/01-invariants.md", "backend/apps/api/views/certificate.py"]
---

# `Certificate` (Certificado emitido)

El PDF emitido, con el `data_snapshot` congelado y el `pdf_sha256` que permite
verificarlo.

**NO es** la plantilla (`TemplateVersion`) ni la inscripción (`PersonEnrollment`), aunque
la relación con la inscripción es 1:1.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `person_enrollment` | OneToOne a `PersonEnrollment` | Un certificado por inscripción (INV-06). |
| `template_version` | FK a `TemplateVersion` | Plantilla usada. |
| `data_snapshot` | JSON | Copia congelada de los datos ([[conceptos/snapshot-congelado]]). |
| `pdf_uri` | texto ≤ 500 | Ruta del PDF guardado. |
| `pdf_sha256` | texto de 64 | Hash del PDF final (verificación). |
| `issued_at` | fecha y hora | Momento de emisión. |
| `expires_at` | fecha y hora, nula | Vencimiento opcional. |
| `order`, `order_leaf_index`, `order_proof` | FK `PROTECT`, entero, JSON; nulos | Pertenencia a la orden de emisión firmada (RF-26): los tres van juntos o ninguno (`ck_certificate_order`). Ver [[entidades/issuance-order]]. |

Orden: `-issued_at`.

## Estado: derivado, no almacenado

No existe columna `status`. El estado sale de la existencia de una `CertificateRevocation`:

- Sin revocación: **`issued`**.
- Con revocación: **`revoked`**.

Regla del proyecto: si un estado se puede derivar, no se guarda. Ver [[conceptos/revocacion]].

## Creación

Solo se crea desde una `PersonEnrollment` en `pending`, y es idempotente por inscripción
(INV-06). Ver [[conceptos/emision-por-lote]].

## Operaciones

- `/admin/certificates` (lista) y `/admin/certificates/[id]` (detalle, revocar, descargar).
- API: `/certificates`, `/certificates/{id}`, `/certificates/{id}/download`, `/certificates/{id}/revoke`.
- Público: `/public/certificates/{token}/download` ([[conceptos/verificacion-publica]]).

## Relacionado
- [[entidades/certificate-revocation]] · [[entidades/verification-token]] · [[entidades/person-enrollment]]
- [[entidades/template-version]] · [[sintesis/maquinas-de-estado]]
