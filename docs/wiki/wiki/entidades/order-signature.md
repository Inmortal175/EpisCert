---
title: "OrderSignature (Firma de orden)"
type: entidad
tags: [entidad, modelo, firma, dnie, rf-26]
source: ["backend/apps/persistence/models/issuance_order.py", "backend/apps/persistence/migrations/0021_signing_immutability.py"]
---

# `OrderSignature` (Firma de orden)

Firma importada y verificada de un espacio de una orden. Es de solo inserción: un trigger
(`order_signature_immutable`) impide actualizarla o borrarla.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `order`, `slot`, `signer` | FK | `slot` es 1:1 (un espacio, una firma); `(order, signer)` es único. |
| `pdf_uri`, `pdf_sha256` | texto | PDF de la orden con esta firma incluida. |
| `certificate_serial`, `certificate_fingerprint` | texto | Identifican el certificado del firmante. |
| `signed_at`, `signed_at_source` | fecha, `system` o `tsa` | Sin sello de tiempo, la hora es la de importación. |
| `revocation_checked_at`, `revocation_method` | fecha, `ocsp`, `crl` o `none` | Cómo y cuándo se comprobó la revocación. |

## Relacionado
- [[conceptos/firma-digital-dnie]] · [[entidades/issuance-order]] · [[entidades/order-slot]] · [[entidades/signer]]
