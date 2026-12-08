---
title: "Autenticación del administrador (JWT en cookies)"
type: concepto
tags: [autenticacion, jwt, cookies, sesion, seguridad, login]
source: ["docs/adr/ADR-009-token-storage.md", "docs/adr/ADR-010-jwt-policy.md", "backend/config/settings/base.py", "backend/apps/api/authentication.py", "backend/apps/api/views/auth.py", "backend/apps/api/axes.py", "frontend/lib/auth.tsx"]
---

# Autenticación del administrador (JWT en cookies)

Solo hay un rol: el **Administrador** (single-tenant, RF-19). Los endpoints admin
exigen autenticación (RNF-07). El verificador público no inicia sesión.

## Tokens y cookies (ADR-009)

- Dos tokens JWT: `access` y `refresh`, en **cookies separadas**.
- Cookies `httpOnly` + `Secure` + `SameSite=Strict`. El JavaScript del navegador no las lee.
- `backend/apps/api/authentication.py` autentica a partir de la cookie. `views/auth.py`
  las escribe con `set_cookie` en login y refresh.
- El frontend no guarda tokens en `localStorage`. `frontend/lib/auth.tsx` resuelve la
  sesión al montar, pidiéndola a `GET /auth/me`, y `api-client.ts` envía las cookies
  (`credentials: "include"`).

## Política (ADR-010)

| Aspecto | Comportamiento |
|---|---|
| Access token | 30 min; nunca pasa el fin de la sesión |
| Sesión (refresh) | 12 h desde el login; rotar no la extiende |
| Renovación | El panel renueva cada 20 min y ante un 401 (`frontend/lib/session.ts`) |
| Logout | Revoca la sesión: ver [[entidades/revoked-session]] |
| Reuso de refresh | Revoca todas las sesiones del usuario y audita `refresh_reuse_detected` |
| Cambio de contraseña | Invalida access y refresh |
| Firma | HS256 con `JWT_SIGNING_KEY` |

Endpoints: `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`.

## Bloqueo por intentos fallidos (RNF-30)

`django-axes` bloquea por par (IP, usuario): **5 intentos** fallidos (`AXES_FAILURE_LIMIT`)
y enfriamiento de **15 min**. Un login correcto reinicia el contador. El bloqueo se
registra en base de datos (`AxesDatabaseHandler`) y usa `apps/api/axes.py`.

## Pendiente
- ADR-010 pide alertar al administrador ante un reuso; hoy solo se audita.
- Rotación de la clave de firma con `kid`: no implementada.

## Relacionado
- [[conceptos/anti-enumeracion-y-rate-limit]] · [[conceptos/same-origin-proxy]]
- [[sintesis/referencia-api]] · [[fuentes/adr-indice]]
