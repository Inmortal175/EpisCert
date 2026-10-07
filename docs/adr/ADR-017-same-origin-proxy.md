# ADR-017 — Proxy same-origin (Next.js) para el acceso al API

**Estado**: Aceptado
**Fecha**: 2026-10-06
**Decisores**: Arquitecto, Dev frontend, Dev backend
**Requisitos afectados**: RF-19, RNF-23, RNF-30
**Controles ISO 27001**: A.8.20, A.8.24

---

## Contexto

ADR-009 decidió almacenar los JWT en cookies `httpOnly` + `Secure` +
`SameSite=Strict`. `SameSite=Strict` solo se envía cuando frontend y
backend son **same-site**; en desarrollo con orígenes distintos
(`localhost:3000` → `localhost:8000`) funciona por casualidad (los
puertos no cuentan para el *site*), pero deja de funcionar cuando el
host difiere. Además, en los E2E Playwright ejecuta Chromium **dentro
del contenedor `frontend`**, donde el backend no es alcanzable como
`localhost:8000` (es `backend:8000`), y `backend` ≠ `localhost` es
cross-site: la cookie `SameSite=Strict` no viajaría.

Un backend expuesto directamente al navegador también amplía la
superficie de ataque y obliga a mantener CORS + `credentials`.

## Opciones consideradas

### Opción A — CORS + `credentials: include` (statu quo)
- **Pro**: sin capa extra.
- **Contra**: `SameSite=Strict` rompe cuando el host difiere;
  E2E en contenedor no puede usar `localhost:8000`; requiere CORS.
- **Veredicto**: ❌ Insuficiente.

### Opción B — `host.docker.internal` + CORS
- **Pro**: mantiene cross-origin.
- **Contra**: específico de Docker Desktop (rompe en Linux/CI);
  sigue dependiendo de CORS.
- **Veredicto**: ❌ Rechazada.

### Opción C — Proxy same-origin en Next.js (`rewrites`)
- **Pro**: el navegador solo habla con su propio origen (`/api/v1/*`);
  cookies first-party (`SameSite=Strict` funciona en dev, E2E y prod);
  sin CORS; el backend no es alcanzable desde el navegador.
- **Contra**: una capa de proxy; hay que reenviar `X-Forwarded-*` en prod.
- **Veredicto**: ✅ Aceptada.

## Decisión

**Se adopta la Opción C**: el navegador llama siempre a `/api/v1/*` en
su propio origen y el servidor Next reenvía al backend mediante
`rewrites`.

```ts
// frontend/next.config.ts
const backendUrl = process.env.BACKEND_URL ?? "http://backend:8000";

async rewrites() {
  return [
    { source: "/api/v1/:path*", destination: `${backendUrl}/api/v1/:path*` },
  ];
}
```

Variables:
- `NEXT_PUBLIC_API_URL=/api/v1` (relativa, same-origin).
- `BACKEND_URL=http://backend:8000` (interno; `http://localhost:8000` si
  se corre `next dev` en el host).

## Consecuencias

### Positivas
- `SameSite=Strict` funciona en todos los flujos (dev, E2E, prod).
- Sin CORS activo; una sola URL base (`/api/v1`).
- El backend no queda expuesto al navegador (ISO 27001 A.8.20).
- Cookies manejadas por el navegador: nunca se leen desde JS.

### Negativas
- Una capa de proxy que puede necesitar ajustes de headers en prod.
- Requiere `USE_X_FORWARDED_HOST`/`SECURE_PROXY_SSL_HEADER` si el
  proxy termina TLS.

### Neutras
- `CORS_ALLOWED_ORIGINS` se mantiene por compatibilidad mientras haya
  cualquier cliente cross-origin, pero el frontend ya no lo usa.

## Implementación

- `frontend/next.config.ts`: rewrite `/api/v1/:path*` → `BACKEND_URL`.
- `frontend/lib/api-client.ts`: `baseUrl = NEXT_PUBLIC_API_URL`,
  `credentials: "include"`.
- Cookies del backend sin cambios (ADR-009): `Path=/api` (access),
  `Path=/api/v1/auth` (refresh); `HttpOnly`, `SameSite=Strict`,
  `Secure` en prod.

## Referencias
- ADR-009 — Almacenamiento de tokens JWT en el cliente.
- MDN: "SameSite cookies".
- ISO 27001:2022 A.8.20, A.8.24.
