---
title: "IssuanceOrder (Orden de emisión)"
type: entidad
tags: [entidad, modelo, firma, dnie, rf-26, merkle]
source: ["backend/apps/persistence/models/issuance_order.py", "backend/apps/persistence/migrations/0021_signing_immutability.py", "docs/spec/01-invariants.md"]
---

# `IssuanceOrder` (Orden de emisión)

Documento que firman de 1 a 4 personas para autorizar la emisión de una promoción (RF-26,
INV-15). Compromete los datos de cada participante mediante la raíz de un árbol de Merkle.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `enrollment`, `template_version` | FK `PROTECT` | Promoción y versión de plantilla cubiertas. |
| `template_version_sha256` | texto de 64 | `pdf_sha256` de la plantilla al crear la orden. |
| `code` | texto ≤ 30 | Único. |
| `participants_count` | entero ≥ 1 | Fija el tamaño del árbol. |
| `data_root` | hex de 64 | Raíz de Merkle. |
| `order_salt` | hex de 32 a 64 | Sal privada (≥ 16 bytes). |
| `required_signatures` | 1 a 4 | `CHECK` en la base de datos. |
| `pdf_uri`, `pdf_sha256` | texto | PDF inicial, sin firmas. |
| `voided_at`, `void_reason` | fecha y texto | Anulación. |

## Reglas

- Un trigger (`issuance_order_immutable`) impide cambiar lo comprometido y borrar la orden;
  solo se puede anular, una vez.
- El estado se **deriva**: anulada si `voided_at` existe; en espera o autorizada según las
  firmas frente a `required_signatures`. No hay columna de estado.
- Los certificados emitidos bajo la orden guardan `order`, `order_leaf_index` y `order_proof`.

## Relacionado
- [[conceptos/firma-digital-dnie]] · [[entidades/order-slot]] · [[entidades/order-signature]] · [[entidades/certificate]] · [[entidades/signer]]
