---
title: "OrderLeaf (Hoja de orden)"
type: entidad
tags: [entidad, modelo, firma, merkle, rf-26]
source: ["backend/apps/persistence/models/issuance_order.py", "backend/apps/persistence/migrations/0022_order_leaf.py", "backend/apps/persistence/migrations/0023_order_leaf_immutability.py"]
---

# `OrderLeaf` (Hoja de orden)

Hoja comprometida del árbol de Merkle de una orden: una por participante cubierto, creada junto con la orden.
Permite comprobar cada fila al emitir sin depender de las demás: si los datos de un participante cambiaron,
solo su hoja deja de coincidir y esa fila falla con `order_data_mismatch` (RN-26.10, RN-09.2).
Es de solo inserción: un trigger (`order_leaf_immutable`) impide actualizarla o borrarla.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `order`, `person_enrollment` | FK | `(order, person_enrollment)` es único. |
| `leaf_index` | entero | Posición en el árbol (orden por id de `PersonEnrollment`); `(order, leaf_index)` es único. |
| `leaf_hash` | texto hex de 64 | `SHA-256(0x00 ‖ sal ‖ JSON canónico)`; la sal es privada, así que no revela el DNI. |

## Relacionado
- [[conceptos/firma-digital-dnie]] · [[entidades/issuance-order]] · [[entidades/certificate]]
