---
title: "VerificationToken (Token de verificación)"
type: entidad
tags: [entidad, modelo, token, qr, verificacion]
source: ["backend/apps/persistence/models/verification_token.py", "docs/spec/00-glossary.md", "docs/spec/01-invariants.md", "docs/adr/ADR-004-opaque-qr-token.md"]
---

# `VerificationToken` (Token de verificación)

Token opaco asociado 1:1 a un `Certificate`. Se codifica en el QR y en la URL
`/verify/{token}`. **No** contiene el DNI ni ningún dato identificable (INV-07).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `certificate` | OneToOne a `Certificate` | Un token por certificado. |
| `token` | texto de 64, **único**, indexado | Generado con `secrets.token_urlsafe(32)` (≥ 43 caracteres). |
| `created_at` | fecha y hora | Al emitir. |
| `expires_at` | fecha y hora, nula | Vencimiento opcional. |
| `scan_count` | entero positivo, por defecto 0 | Número de consultas. Se incrementa de forma atómica en cada verificación por token. |

## Reglas

- Nunca se reutiliza. Se crea al emitir.
- Cada consulta pública por token incrementa `scan_count` y queda auditada ([[conceptos/verificacion-publica]]).

## Relacionado
- [[conceptos/token-qr-opaco]] · [[entidades/certificate]]
- [[conceptos/anti-enumeracion-y-rate-limit]]
