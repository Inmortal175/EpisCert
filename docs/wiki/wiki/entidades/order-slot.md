---
title: "OrderSlot (Espacio de firma)"
type: entidad
tags: [entidad, modelo, firma, rf-26]
source: ["backend/apps/persistence/models/issuance_order.py"]
---

# `OrderSlot` (Espacio de firma)

Posición numerada de una firma dentro de una orden, con su cargo y, si se desea, el firmante
designado (RN-26.17).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `order` | FK a `IssuanceOrder` | Orden a la que pertenece. |
| `number` | 1 a 4 | Único por orden (`CHECK` y `UNIQUE`). |
| `role` | texto ≤ 100 | Cargo, por ejemplo "Director". |
| `designated_signer` | FK a `Signer`, opcional | Si existe, solo esa persona firma el espacio. |

## Relacionado
- [[entidades/issuance-order]] · [[entidades/order-signature]] · [[entidades/signer]]
