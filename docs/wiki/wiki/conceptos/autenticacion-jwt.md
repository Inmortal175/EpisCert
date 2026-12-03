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

| Aspecto | Decisión en ADR-010 | Configuración real (`base.py`) |
|---|---|---|
| Vida del access token | 15 min | **30 min** (ver [[sintesis/inconsistencias-detectadas]]) |
| Vida del refresh token | 7 días | 7 días |
| Rotación | Cada refresh invalida el anterior (RTR) | `ROTATE_REFRESH_TOKENS = True` |
| Reuso de refresh | Invalida todos los refresh del usuario, registra `AuditLog(action="refresh_reuse_detected")` y alerta | Según ADR; no verificado en esta pasada |
| Logout | Blacklist del access y refresh actuales | Según ADR; no verificado en esta pasada |
| Firma | HS256 con secreto ≥ 256 bits | `JWT_SIGNING_KEY` (por defecto usa `SECRET_KEY`) |

Endpoints: `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`.

## Bloqueo por intentos fallidos (RNF-30)

`django-axes` bloquea por par (IP, usuario): **5 intentos** fallidos (`AXES_FAILURE_LIMIT`)
y enfriamiento de **15 min**. Un login correcto reinicia el contador. El bloqueo se
registra en base de datos (`AxesDatabaseHandler`) y usa `apps/api/axes.py`.

## Riesgos conocidos
- `base.py` define `SECRET_KEY` con valor de desarrollo por defecto y `prod.py` no
  rechaza ese valor. Ver [[sintesis/seguridad-y-privacidad]].

## Relacionado
- [[conceptos/anti-enumeracion-y-rate-limit]] · [[conceptos/same-origin-proxy]]
- [[sintesis/referencia-api]] · [[fuentes/adr-indice]]
