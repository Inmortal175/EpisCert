---
title: "Asset (Recurso de imagen)"
type: entidad
tags: [entidad, modelo, imagen, storage, sha256]
source: ["backend/apps/persistence/models/asset.py", "docs/spec/00-glossary.md", "backend/apps/api/views/asset.py"]
---

# `Asset` (Recurso de imagen)

Archivo de imagen que se usa en una plantilla o en la marca: firma, sello, logo o QR.
Se identifica por su hash SHA-256.

**NO es** el PDF de la plantilla: eso es `TemplateVersion.pdf_uri`.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `kind` | enum `AssetKind` | `signature` (firma), `seal` (sello), `logo`, `qr`. |
| `uri` | texto ≤ 500 | Ruta en el almacenamiento. |
| `sha256` | texto de 64 | Hash del contenido. |
| `mime` | texto ≤ 100 | Tipo MIME. |
| `created_at` | fecha | Automática. |

Orden: `-created_at` (más reciente primero).

## Uso

- Lo referencia `ImagePlacement.asset`.
- El logo de la marca es un `Asset` referenciado desde `ThemeSettings.logo_asset`.
- API: `/assets` (lista y alta), `/assets/qr` (QR), `/assets/{id}`, `/assets/{id}/content` (contenido binario).
- Validación de imágenes subidas (RNF-32): ver [[sintesis/seguridad-y-privacidad]].

## Relacionado
- [[entidades/image-placement]] · [[entidades/theme-settings]] · [[conceptos/almacenamiento-de-archivos]]
