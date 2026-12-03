---
title: "EmailLog (Registro de envío)"
type: entidad
tags: [entidad, modelo, email, log, inmutable]
source: ["backend/apps/persistence/models/email_log.py", "backend/apps/persistence/migrations/0010_emaillog_immutable.py", "docs/spec/01-invariants.md"]
---

# `EmailLog` (Registro de envío)

Bitácora de cada intento de envío de correo de un certificado. Es **insert-only**:
una vez escrita, una fila no cambia (INV-10, RNF-41).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `certificate` | FK a `Certificate` | Certificado enviado. |
| `email` | correo ≤ 255 | Destinatario. |
| `status` | texto ≤ 20 | `sent` (Enviado), `error` (Error) o `skipped` (Omitido). |
| `reason` | texto ≤ 100 | Motivo corto (por ejemplo, sin email). |
| `error` | texto | Detalle del error SMTP. |
| `sent_at` | fecha y hora, nula | Momento del envío exitoso. |
| `created_at` | fecha y hora | Automática. Orden: más reciente primero. |

## Inmutabilidad

Dos capas: el repositorio solo expone inserciones y la migración
`0010_emaillog_immutable` agrega un trigger en base de datos que rechaza
modificaciones.

## Relacionado
- [[conceptos/envio-de-email]] · [[entidades/certificate]] · [[entidades/email-settings]]
- [[fuentes/invariantes]] (INV-10)
