---
title: "RevokedSession (Sesión revocada)"
type: entidad
tags: [entidad, modelo, autenticacion, sesion, seguridad]
source: ["backend/apps/persistence/models/revoked_session.py", "backend/apps/api/tokens.py"]
---

# `RevokedSession` (Sesión revocada)

Una fila por sesión cerrada del administrador. Mientras exista, ningún access ni refresh
de esa sesión es válido, aunque no haya expirado.

| Campo | Notas |
|---|---|
| `session_id` | Claim `sid` de los tokens. Único. |
| `expires_at` | Pasada la fecha, la fila se borra. |
| `created_at` | Momento de la revocación. |

## Relacionado
- [[conceptos/autenticacion-jwt]]
