---
title: "Mapa del frontend (rutas y componentes)"
type: sintesis
tags: [frontend, nextjs, rutas, componentes, editor, mapa]
source: ["frontend/app/", "frontend/components/", "frontend/lib/", "frontend/messages/es-PE.json", "frontend/tests/"]
---

# Mapa del frontend

Next.js 15 con App Router y TypeScript, en `frontend/`. Tailwind y componentes tipo
shadcn/ui en `components/ui/`. El editor de plantillas usa react-konva. El visor de PDF
usa pdfjs-dist.

## Rutas de páginas (24 `page.tsx`)

### Públicas

| Ruta | Qué muestra | Archivo |
|---|---|---|
| `/` | Home con buscador por DNI (RF-23). | `app/page.tsx` |
| `/login` | Inicio de sesión del administrador. | `app/login/page.tsx` |
| `/verify/[token]` | Resultado de verificación de un certificado. | `app/verify/[token]/page.tsx` |

`/verify` (sin token) no tiene página: `app/verify/route.ts` responde un redirect `301` a `/`.

### Administración (`/admin`, protegida)

| Ruta | Qué hace | Componentes clave |
|---|---|---|
| `/admin` | Panel con contadores. | `dashboard-counters` |
| `/admin/certificate-types` | Lista de tipos. | `data-table` |
| `/admin/certificate-types/new` | Alta de tipo. | `certificate-type-form` |
| `/admin/certificate-types/[id]/edit` | Editar tipo. | `certificate-type-form` |
| `/admin/certificate-types/[id]/configure-fields` | Declarar campos. | `fields-manager` |
| `/admin/templates` | Lista de plantillas. | `edit-template-dialog` |
| `/admin/templates/new` | Nueva plantilla. | `upload-pdf-field` |
| `/admin/templates/[id]` | Editor de la versión, guardar y publicar. | `editor/*`, `publish-button`, `save-button`, `preview-dialog`, `new-version-dialog` |
| `/admin/templates/[id]/versions/[versionId]` | Ver una versión concreta. | `pdf-canvas`, `view-pdf-button` |
| `/admin/enrollments` | Lista de promociones. | `data-table` |
| `/admin/enrollments/new` | Nueva promoción. | `participant-form` |
| `/admin/enrollments/[id]` | Participantes, estado y acciones. | `add-participant-dialog`, `edit-enrollment-dialog`, `participant-actions`, `send-emails-button` |
| `/admin/enrollments/[id]/upload` | Cargar Excel. | `excel-upload-form`, `template-download-button` |
| `/admin/enrollments/[id]/issue` | Emitir certificados. | `issue-panel` |
| `/admin/certificates` | Lista de certificados emitidos. | `data-table` |
| `/admin/certificates/[id]` | Detalle, descargar y revocar. | `revoke-dialog`, `view-pdf-button` |
| `/admin/audit` | Auditoría con filtros. | `data-table`, `lib/csv.ts` |
| `/admin/signing` | Firmantes autorizados y modo «orden firmada obligatoria» (T-276). | `signers-manager` |
| `/admin/settings` | Índice de configuración. | — |
| `/admin/settings/email` | Credenciales SMTP y prueba. | `email-settings-form` |
| `/admin/settings/branding` | Color y logo. | `branding-settings-form` |
| `/admin/settings/institution` | Identidad institucional: textos, datos de contacto, vista previa del correo (RN-25.15), color y logo. | `institution-settings-form`, `certificate-email-preview`, `branding-settings-form` |

El layout `app/admin/layout.tsx` monta `admin-shell` (barra lateral responsive con
`admin-nav` y breadcrumbs).

## Editor de plantillas

`components/admin/templates/editor/`:

| Componente | Función |
|---|---|
| `pdf-canvas.tsx` | Lienzo sobre el PDF de fondo. |
| `placements-layer.tsx` | Capa de placements (Konva). |
| `field-palette.tsx`, `asset-palette.tsx` | Paleta de campos y de imágenes. |
| `objects-panel.tsx` | Lista accesible de objetos (multi-selección). |
| `format-panel.tsx` | Formato de párrafo (negrita, cursiva, subrayado, alineación). |
| `editor-toolbar.tsx` | Herramientas del editor y zoom. |
| `save-button.tsx`, `publish-button.tsx`, `preview-dialog.tsx` | Guardar, publicar y previsualizar. |

Estado en `lib/stores/template-editor-store.ts`. Geometría en `lib/editor/` (`coordinates.ts`,
`diff.ts`, `payloads.ts`, `tools.ts`). Ver [[conceptos/coordenadas-relativas]].

## Capa de datos del cliente

- `lib/api-client.ts`: cliente HTTP. Envía cookies (`credentials: "include"`) y normaliza errores RFC 7807.
- `lib/api/resources/*.ts`: un módulo por recurso (`certificate-types`, `certificates`, `enrollments`, `persons`, `templates`, `template-versions`, `placements`, `assets`, `audit-logs`, `email`, `theme`).
- `lib/api/hooks/`: `useApiQuery`, `useApiMutation`, `useApiError`.
- `lib/types.d.ts`: tipos generados desde el contrato OpenAPI (`make fe-types`).
- `lib/validation/*.ts`: validación de formularios por dominio.
- `lib/auth.tsx`: sesión por cookie.
- `lib/theme/contrast.ts`: contraste del color de marca. Ver [[conceptos/branding-y-tema]].

## Componentes públicos

`components/public/`: `home-search.tsx` (buscador por DNI), `token-verification.tsx`
(resultado y enlace de regreso), `certificate-actions.tsx` (descarga), `footer.tsx`.

## Accesibilidad y responsive

- Sidebar admin colapsable en móvil (iteración 30). Tablas con reflow o scroll contenido (RNF-44).
- Objetivos táctiles ≥ 44 px y paginación de 10 filas en admin y 5 en la búsqueda pública (RNF-44).
- Idioma de la UI: `frontend/messages/es-PE.json` (RNF-17).

## Pruebas

- Unitarias (Vitest, jsdom): `frontend/tests/unit/` espeja la estructura de `app/`, `components/` y `lib/`.
- Cobertura de rutas de esta wiki: `frontend/tests/unit/wiki/routes.test.ts`.
- End-to-end (Playwright): `frontend/tests/e2e/` (auth, editor, certificate types, recursos, email, PDF).

## Relacionado
- [[sintesis/referencia-api]] · [[conceptos/same-origin-proxy]] · [[conceptos/autenticacion-jwt]]
- [[entidades/template-version]] · [[entidades/certificate]] · [[entidades/enrollment]]
