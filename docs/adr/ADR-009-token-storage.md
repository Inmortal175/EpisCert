# ADR-009 — Almacenamiento de tokens JWT en el cliente

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend, Dev frontend
**Requisitos afectados**: RF-19, RNF-23, RN-19.8
**Controles ISO 27001**: A.8.5, A.8.24

---

## Contexto

El sistema emite JWT (`access` + `refresh`) al autenticar al Administrador.
Necesitamos decidir **dónde** se almacenan en el navegador, considerando:

- El frontend es Next.js (App Router) con SSR y Client Components.
- Los tokens permiten acceso total al panel de administración.
- El sistema debe pasar auditoría ISO 27001.
- Los ataques a considerar son XSS, CSRF y robo de tokens.

## Opciones consideradas

### Opción A — `localStorage`
- **Pro**: Simple, accesible desde JS en cliente y SSR (si se copia).
- **Contra**: Accesible por cualquier JS en el dominio. Un XSS lo roba trivialmente.
- **Veredicto**: ❌ Rechazada.

### Opción B — `sessionStorage`
- **Pro**: Se limpia al cerrar la pestaña.
- **Contra**: Mismos problemas de XSS que `localStorage`.
- **Veredicto**: ❌ Rechazada.

### Opción C — Cookies `httpOnly` + `Secure` + `SameSite=Strict`
- **Pro**: No accesible desde JS (inmune a robo por XSS). `SameSite=Strict` mitiga CSRF. El navegador las envía automáticamente.
- **Contra**: SSR debe reenviar cookies en fetch. El frontend no puede leer el token; requiere endpoint `/auth/me`.
- **Veredicto**: ✅ Aceptada.

### Opción D — En memoria (contexto de React) + refresh por cookie
- **Pro**: Access token nunca persiste; refresh en cookie httpOnly.
- **Contra**: Complejidad alta; el access se pierde al recargar.
- **Veredicto**: ⚠️ Considerada como evolución futura.

## Decisión

**Se adopta la Opción C**: tokens almacenados en cookies `httpOnly` + `Secure` + `SameSite=Strict`.

Detalles:
- `access` y `refresh` van en cookies separadas.
- `SameSite=Strict` en ambos.
- `Secure=true` (solo HTTPS).
- `HttpOnly=true` (no accesible desde JS).
- `Path=/api` para el access, `Path=/api/v1/auth` para el refresh (limita exposición).
- El frontend obtiene el perfil vía `GET /api/v1/auth/me`.

## Consecuencias

### Positivas
- Inmune a robo de tokens por XSS.
- CSRF mitigado por `SameSite=Strict`.
- Cumple RNF-23 y RN-19.8.
- Controles ISO 27001 A.8.5 y A.8.24 cubiertos.

### Negativas
- El frontend no puede leer el token; debe confiar en el backend.
- SSR debe reenviar cookies en cada `fetch`.
- Requiere endpoint `/auth/me` (nuevo).
- Requiere configuración CORS con `credentials: include`.

### Neutras
- Logout debe borrar cookies en el servidor (no solo en cliente).
- El refresh se renueva vía cookie; el cliente no ve el token.

## Implementación

### Backend (Django)
```python
# Login: emitir cookies
response.set_cookie(
    "access_token", str(refresh.access_token),
    httponly=True, secure=True, samesite="Strict",
    max_age=15 * 60, path="/api",
)
response.set_cookie(
    "refresh_token", str(refresh),
    httponly=True, secure=True, samesite="Strict",
    max_age=7 * 24 * 3600, path="/api/v1/auth",
)
```

### Frontend (Next.js)
```typescript
// lib/api.ts
export async function apiFetch(path: string, init?: RequestInit) {
  return fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",  // envía cookies
    headers: {
      ...init?.headers,
      "Content-Type": "application/json",
    },
  });
}
```

## Referencias
- OWASP: "JWT Cheat Sheet"
- OWASP: "Session Management Cheat Sheet"
- ISO 27001:2022 A.8.5, A.8.24