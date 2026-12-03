---
title: "CertificateRevocation (Revocación)"
type: entidad
tags: [entidad, modelo, revocacion, estado]
source: ["backend/apps/persistence/models/certificate_revocation.py", "docs/spec/00-glossary.md", "backend/apps/application/revocation/service.py"]
---

# `CertificateRevocation` (Revocación)

Registro de que un `Certificate` fue revocado, con motivo, fecha y actor. **La existencia
de esta fila define el estado `revoked`.**

**NO es** un cambio de estado de `Certificate`: `Certificate` no tiene columna de estado.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `certificate` | OneToOne a `Certificate` | Como mucho una revocación por certificado. |
| `reason` | texto | Motivo obligatorio. |
| `revoked_at` | fecha y hora | Momento de la revocación. |
| `revoked_by` | texto ≤ 100, opcional | Actor (vacío si no se registra). |

## Reglas

- No se puede revocar dos veces: la relación 1:1 lo impide.
- `RevocationService.revoke(certificate_id, reason, actor)` la crea y registra `AuditLog`.
- La verificación pública expone `revoked_at` y `revocation_reason` ([[conceptos/verificacion-publica]]).

## Relacionado
- [[conceptos/revocacion]] · [[entidades/certificate]] · [[conceptos/auditoria]]
