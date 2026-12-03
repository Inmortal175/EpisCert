---
title: "ThemeSettings (Configuración de tema)"
type: entidad
tags: [entidad, modelo, branding, tema, singleton]
source: ["backend/apps/persistence/models/theme_settings.py", "backend/apps/api/views/theme_settings.py", "docs/adr/ADR-024-branding-configuration-strategy.md"]
---

# `ThemeSettings` (Configuración de tema)

Color primario y logo de la aplicación. Es un **singleton**: una sola fila con `id = 1`
(`ck_theme_settings_singleton`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `id` | entero pequeño, clave | Siempre `1`. |
| `primary_color` | texto de 7 | Por defecto `#2563eb`. Validado con la expresión `^#[0-9A-Fa-f]{6}$`. |
| `logo_asset` | FK nullable a `Asset` | Logo de la marca (kind `logo`). |
| `created_at`, `updated_at` | fechas | |

## Operaciones

- Administración: `GET` y `PUT` `/theme-settings`, en `/admin/settings/branding`.
- Público: `GET /public/theme-settings` (color) y `GET /public/theme-settings/logo`. El layout lo lee al renderizar en el servidor ([[conceptos/branding-y-tema]]).

**Nota**: estos endpoints no aparecen en el contrato OpenAPI ([[fuentes/contrato-openapi]]).

## Relacionado
- [[conceptos/branding-y-tema]] · [[entidades/asset]] · [[fuentes/adr-indice]] (ADR-024)
