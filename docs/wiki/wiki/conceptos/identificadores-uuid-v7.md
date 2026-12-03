---
title: "Identificadores UUID v7"
type: concepto
tags: [uuid, identificadores, base-de-datos, rnf-38]
source: ["docs/adr/ADR-018-uuid-v7.md", "backend/apps/persistence/models/base.py", "backend/apps/domain/ids.py"]
---

# Identificadores UUID v7

Las entidades nuevas usan **UUID v7** como clave primaria (ADR-018, RNF-38). Un UUID v7
empieza con la marca de tiempo, así que se ordena por creación y las inserciones son
más eficientes en índices B-tree que con UUID v4.

## Implementación

- Librería `uuid-utils` (Rust, con wheels para Linux, macOS y Windows; ~10× más rápida que `uuid6`).
- `UUIDModel` (`persistence/models/base.py`) define `id = UUIDField(primary_key=True, default=new_id, editable=False)`.
- `apps/domain/ids.py` expone la función `new_id` para que el dominio genere IDs sin importar Django.

## Identificadores no secuenciales

Los IDs que aparecen en URLs públicas (tokens QR, rutas de verificación) no son
UUID: son tokens opacos de ≥ 256 bits ([[conceptos/token-qr-opaco]]). Así no se puede
enumerar nada adivinando IDs.

## Relacionado
- [[conceptos/anti-enumeracion-y-rate-limit]] · [[sintesis/modelo-de-datos]]
- [[fuentes/requisitos-no-funcionales]] (RNF-38)
