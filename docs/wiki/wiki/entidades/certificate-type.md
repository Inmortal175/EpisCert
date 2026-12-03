---
title: "CertificateType (Tipo de certificado)"
type: entidad
tags: [entidad, modelo, certificate-type, catalogo]
source: ["backend/apps/persistence/models/certificate_type.py", "docs/spec/00-glossary.md", "backend/apps/api/views/certificate_type.py"]
---

# `CertificateType` (Tipo de certificado)

Categoría lógica de certificado, por ejemplo "Curso Python 2025 – Básico". Define qué
campos requiere (`FieldDefinition`) y qué plantilla usa al emitir.

**NO es** una emisión (`Certificate`) ni una promoción (`Enrollment`).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID v7 | Clave primaria ([[conceptos/identificadores-uuid-v7]]). |
| `code` | texto ≤ 50, único | Autogenerado `CT-AÑO-NNNN` (INV-11, [[conceptos/codigos-autogenerados]]). |
| `name` | texto ≤ 255 | Nombre visible. |
| `description` | texto | Opcional. |
| `active` | booleano | Por defecto `true`. Se desactiva, no se elimina si tiene emisiones. |
| `active_version` | FK nullable a `TemplateVersion` | Versión vigente para emitir (ADR-022). |
| `created_at`, `updated_at` | fechas | De `TimeStampedModel`. |

Orden por defecto: `name`.

## Relaciones

- Tiene muchos `FieldDefinition` (campos declarados).
- Tiene muchas `Template` (agrupadores de versiones) y muchos `Enrollment` (promociones).
- Su `active_version` apunta a una `TemplateVersion` publicada.

## Operaciones

- Crear, listar, editar, desactivar: `/admin/certificate-types`, `/new`, `/[id]/edit`.
- Configurar campos: `/admin/certificate-types/[id]/configure-fields` (`fields-manager`).
- API: `/certificate-types`, `/certificate-types/{id}`, `/certificate-types/{id}/fields`, `/certificate-types/{id}/fields/{field_id}`.

## Relacionado
- [[entidades/field-definition]] · [[entidades/template]] · [[entidades/enrollment]]
- [[entidades/certificate-type-sequence]] · [[conceptos/versionado-de-plantillas]]
- [[fuentes/casos-de-uso]] (US-09)
