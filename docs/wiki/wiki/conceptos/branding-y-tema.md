---
title: "Branding y tema visual configurable"
type: concepto
tags: [branding, tema, logo, color, ssr, configuracion]
source: ["docs/adr/ADR-024-branding-configuration-strategy.md", "backend/apps/persistence/models/theme_settings.py", "backend/apps/api/views/theme_settings.py", "frontend/lib/theme/contrast.ts", "frontend/app/admin/settings/branding/page.tsx"]
---

# Branding y tema visual configurable

El administrador puede cambiar el **color primario** y el **logo** de la aplicación
desde `/admin/settings/branding`, sin tocar código. Se cubre con ADR-024 (estado:
Aceptado) y con la iteración 29.

## Modelo

`ThemeSettings` es un singleton (`id = 1`, `ck_theme_settings_singleton`) con:

- `primary_color`: color en hexadecimal.
- `logo_asset`: FK nullable a `Asset` (tipo logo).

## Decisión: SSR inline (ADR-024)

Se descartó aplicar el color con `useEffect` en el cliente, porque provocaba un parpadeo
(FOUC) y añadía un provider solo para dos variables CSS. Se adoptó:

1. `layout.tsx` (Server Component) pide la configuración con un timeout corto (300 ms).
2. Si falla o tarda, usa el valor por defecto.
3. Inyecta un `<style>` inline **antes** de renderizar el árbol. El color ya llega en el HTML.

## Accesibilidad del color

`frontend/lib/theme/contrast.ts` calcula el contraste del color elegido frente al texto
antes de guardarlo.

## Endpoints

| Endpoint | Uso |
|---|---|
| `GET` / `PUT` `/theme-settings` | Administración (autenticado). |
| `GET` `/public/theme-settings` | Lectura pública para el layout SSR. |
| `GET` `/public/theme-settings/logo` | Logo público. |

**Nota**: estos endpoints existen en `backend/apps/api/urls.py` pero no están en el
contrato OpenAPI. Ver [[fuentes/contrato-openapi]].

## Pendiente de spec
ADR-024 cita **RF-24**, **INV-13** y **US-11**, que no están declarados en la
especificación. Ver [[sintesis/inconsistencias-detectadas]].

## Relacionado
- [[entidades/theme-settings]] · [[entidades/asset]]
- [[sintesis/mapa-frontend]] · [[conceptos/same-origin-proxy]]
