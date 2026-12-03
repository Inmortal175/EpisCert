---
title: "Proxy same-origin del API"
type: concepto
tags: [proxy, next, rewrites, cookies, same-origin]
source: ["docs/adr/ADR-017-same-origin-proxy.md", "docker-compose.dev.yml", "frontend/lib/api-client.ts"]
---

# Proxy same-origin del API

El navegador **siempre** llama a `/api/v1/*` en su propio origen. El servidor de Next.js
reenvía esas llamadas al backend con `rewrites` (ADR-017). Para el navegador, frontend y
API son el mismo sitio.

## Por qué

- Las cookies `httpOnly` de autenticación ([[conceptos/autenticacion-jwt]]) viajan sin problemas de CORS ni `SameSite` cross-site.
- El backend no necesita exponer su dominio al navegador.

## Configuración

| Variable | Valor por defecto en Compose | Uso |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `/api/v1` | Prefijo que usa el cliente. |
| `BACKEND_URL` | `http://backend:8000` | Destino del `rewrite` dentro de la red de Docker. |
| `NEXT_PUBLIC_BASE_URL` | `http://localhost:3000` | Base pública (enlaces de verificación en el email). |

`frontend/lib/api-client.ts` usa `credentials: "include"` para enviar las cookies.

## Relacionado
- [[sintesis/configuracion-y-operacion]] · [[sintesis/mapa-frontend]]
- [[conceptos/branding-y-tema]] (SSR consulta el API en el servidor)
