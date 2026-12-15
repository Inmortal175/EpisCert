---
name: data-to-ui
description: Renderizado de datos en interfaces de usuario. Usalo al crear tablas, listados, paneles, contadores o visualizaciones de datos en el frontend.
---

# Datos a UI

Frontend en Next.js 15 (App Router), TypeScript, Tailwind y componentes en `components/ui/`. Las pantallas de datos del admin usan `components/data/` y `components/admin/`.

## Flujo de datos

1. La petición vive en `lib/api/resources/*.ts`. El componente la consume con `lib/api/hooks/` (`useApiQuery`, `useApiMutation`).
2. Cada hook maneja cuatro estados explícitos: cargando (`loading-state`), error (`error-state`, con mensaje de RFC 7807 en español), vacío (`empty-state`) y datos.
3. El componente presentacional recibe datos ya tipados (`lib/types.d.ts`) y no conoce la API.

## Listados y tablas

- Usa `components/data/data-table.tsx` y `pagination.tsx`. Inicio: 10 filas en admin y 5 en la búsqueda pública (RNF-44).
- En móvil, la tabla se convierte en tarjetas o en scroll contenido. Nunca scroll horizontal de la página.
- Estados vacíos con mensaje accionable ("Aún no hay participantes. Carga un Excel para empezar.").
- Fechas y números con `lib/format.ts`, en formato es-PE.

## Visualizaciones y paneles

- Contadores y tarjetas de resumen (ver `dashboard-counters.tsx`) muestran una cifra, una etiqueta y, si aplica, un enlace a la lista.
- Usa color con criterio: no transmitas estado solo con color (agrega icono o texto). Revisa contraste con `lib/theme/contrast.ts`.
- Para gráficos, mantén la leyenda visible y el dato exacto disponible en texto (accesibilidad, RNF-12).

## Accesibilidad mínima

- Objetivos táctiles ≥ 44 px.
- Acciones que borran o revocan piden confirmación con `confirm-dialog.tsx`.
- Tablas con `<th scope>` y títulos de sección con jerarquía de encabezados correcta.

## Verificación

- Pruebas unitarias de componente en `frontend/tests/unit/components/` (estructura desktop y móvil).
- `make fe-typecheck`, `make fe-lint`, `make fe-test`.
- Tras cualquier cambio de UI: `make fe-restart` y recarga con Ctrl+F5 antes de revisar en navegador.
