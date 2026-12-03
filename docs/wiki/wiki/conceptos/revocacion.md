---
title: "Revocación de certificados"
type: concepto
tags: [revocacion, estado, certificado, auditoria]
source: ["docs/spec/00-glossary.md", "docs/spec/02-use-cases.md", "backend/apps/application/revocation/service.py", "backend/apps/persistence/models/certificate_revocation.py"]
---

# Revocación de certificados

Revocar invalida un certificado emitido sin borrarlo (US-07, RF-13). La revocación
queda registrada con su motivo y su actor.

## Modelo

- `CertificateRevocation` es una fila 1:1 opcional con `Certificate`, con `reason`,
  `revoked_at` y `revoked_by`.
- **El estado no es una columna.** `Certificate` está `revoked` si existe una
  `CertificateRevocation` para él, y `issued` si no existe (estado derivado; ver
  [[fuentes/glosario-canonico]]).
- No se puede revocar dos veces: la relación 1:1 lo impide.

## Flujo

1. El Administrador abre `/admin/certificates/[id]` y confirma en el diálogo `revoke-dialog`
   (confirmación obligatoria por la iteración 26).
2. `POST /certificates/{id}/revoke` con el motivo.
3. `RevocationService.revoke(certificate_id, reason, actor)` crea la revocación.
4. Se registra `AuditLog`.
5. A partir de ahí, la verificación pública muestra el certificado como `revoked` con su motivo ([[conceptos/verificacion-publica]]).

El PDF y el QR no cambian: la revocación se consulta en vivo, no se graba en el PDF.

## Relacionado
- [[entidades/certificate-revocation]] · [[entidades/certificate]]
- [[conceptos/auditoria]] · [[sintesis/maquinas-de-estado]]
- [[fuentes/casos-de-uso]] (US-07)
