---
title: "Anti-enumeración y rate limit en endpoints públicos"
type: concepto
tags: [seguridad, rate-limit, anti-enumeracion, publico, throttling]
source: ["docs/adr/ADR-011-public-endpoint-defense.md", "backend/config/settings/base.py", "backend/config/settings/test.py", "backend/apps/api/throttling.py"]
---

# Anti-enumeración y rate limit en endpoints públicos

Los endpoints públicos (`/public/*`) pueden usarse para adivinar qué personas tienen
certificados. ADR-011 aplica cuatro capas de defensa independientes.

## Capa 1: rate limit (RF-20, RNF-08)

| Límite | Valor por defecto | Variable de entorno |
|---|---|---|
| Por IP | `60/min` | `RATE_LIMIT_VERIFY_PER_IP` |
| Por DNI (en `/public/verify`) | `10/min` | `RATE_LIMIT_VERIFY_PER_DNI` |

Los valores vienen de `config/settings/base.py`. En pruebas (`config/settings/test.py`)
se bajan a `3/min` por IP y `2/min` por DNI para que las pruebas de límite sean rápidas.
La clase de throttling está en `apps/api/throttling.py`. Se aplica backoff exponencial
tras varios intentos y la respuesta incluye `Retry-After`.

## Capa 2: anti-enumeración (RF-21, RNF-24)

- Respuesta **uniforme**: un DNI con certificados y uno sin ellos devuelven `200` con
  la misma forma (lista vacía en el segundo caso).
- Tiempo de respuesta constante (desviación objetivo < 50 ms).
- IDs no secuenciales (UUID y tokens ≥ 256 bits).

## Capa 3: lista blanca de campos (RNF-06)

La respuesta pública se construye campo por campo. Campos permitidos:
`certificate_type_name`, `issued_at`, `status`, `token`. Prohibidos: `dni`, `full_name`,
`email`, `row_data`, `data_snapshot`.

## Capa 4: auditoría (RNF-25)

Cada request público queda en `AuditLog` con IP, marca de tiempo, endpoint y resultado.

## Relacionado
- [[conceptos/verificacion-publica]] · [[conceptos/autenticacion-jwt]] (bloqueo del login)
- [[sintesis/seguridad-y-privacidad]] · [[conceptos/auditoria]]
- [[fuentes/requisitos-funcionales]] (RF-20, RF-21)
