# ADR-010 — Política de tokens JWT

**Estado**: Aceptado (actualizado el 2026-12-08: plazos, revocación por sesión)
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-19, RNF-21, RNF-22, RNF-28, RNF-29
**Controles ISO 27001**: A.5.17, A.8.5, A.8.24

---

## Contexto

Debemos definir la política de emisión, expiración, rotación y revocación de JWT para el panel de administración. La política debe cumplir con ISO 27001 y resistir robo de tokens.

## Decisión

### Expiración
| Token | Vida útil | Motivo |
|---|---|---|
| `access` | **30 min** | Se renueva solo mientras la sesión siga viva. |
| `refresh` | **12 horas desde el login** | Una jornada de trabajo; renovar no la extiende. |

### Rotación (RTR — Refresh Token Rotation)
- Cada uso del `refresh` **invalida** el anterior y **emite uno nuevo**.
- El nuevo refresh hereda la expiración original (no se extiende indefinidamente).

### Detección de reuso
- Si un refresh **ya usado** se presenta otra vez → se asume robo.
- Se invalidan **todos** los refresh del usuario.
- Se registra `AuditLog(action="refresh_reuse_detected")`.
- Alerta al Administrador: pendiente (hoy solo queda en la auditoría).

### Revocación
- **Logout** → se revoca la sesión (claim `sid`) en la tabla `revoked_session` de PostgreSQL y se pone el refresh en blacklist. Ningún token de esa sesión vuelve a valer.
- No se usa Redis para revocar: perder o expulsar una entrada reactivaría un token.
- **Cambio de password** → dejan de valer access y refresh (`CHECK_REVOKE_TOKEN`).
- **Sospecha de compromiso** → revocación manual desde panel de admin (fase 2).

### Algoritmo de firma
- **HS256** con secreto ≥ 256 bits generado con CSPRNG.
- **Rotación de clave cada ≤ 90 días** sin invalidar sesiones activas:
  - Se usa `kid` (key id) en el header del JWT.
  - El servidor mantiene las claves vigentes + las anteriores por el tiempo de vida del access.
  - SimpleJWT se extiende con `JWKSView` propio.

### Almacenamiento
- Ver ADR-009 (cookies httpOnly).

### Claims
- `sub`: UUID del usuario.
- `iat`, `exp`, `jti` (JWT ID, para blacklist).
- `token_type`: `access` o `refresh`.
- **Nunca** incluir datos sensibles en los claims.

### Headers
- `Authorization: Bearer <access>`
- El header **nunca** se loguea.

## Consecuencias

### Positivas
- Ventana de exposición mínima.
- Detección temprana de robo de refresh.
- Rotación de claves sin downtime.
- Cumple RNF-21, RNF-22, RNF-28, RNF-29.

### Negativas
- Requiere tabla de blacklist (Redis o Postgres).
- Requiere manejo de múltiples `kid` en el backend.
- Requiere coordinación cliente-servidor para rotación de refresh.

## Implementación

```python
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(hours=12),
    "CHECK_REVOKE_TOKEN": True,
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": env("JWT_SIGNING_KEY"),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "sub",
    "JTI_CLAIM": "jti",
    "TOKEN_TYPE_CLAIM": "token_type",
    "BLACKLIST_ENABLED": True,
}
```

## Referencias
- RFC 7519 (JWT)
- RFC 8725 (JWT Best Current Practices)
- OWASP JWT Cheat Sheet
- ISO 27001:2022 A.5.17, A.8.5, A.8.24