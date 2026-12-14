---
title: "`InstitutionSettings` (Identidad institucional)"
type: entidad
tags: [entidad, modelo, identidad, institucional, singleton, rf-25]
source: ["backend/apps/persistence/models/institution_settings.py", "backend/apps/domain/institution/identity.py", "docs/adr/ADR-025-institutional-identity.md", "docs/spec/03-requirements.md"]
---

# `InstitutionSettings` (Identidad institucional)

Singleton con la identidad de la entidad que emite los certificados (RF-25, ADR-025).
Sustituye a los valores que antes estaban fijados en código, como el autor `UNSCH` de los PDF
o el asunto y cuerpo del correo.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `id` | entero pequeño, clave | Siempre `1` (`ck_institution_settings_singleton`). |
| `entity_name` | texto ≤ 150 | Vacío equivale a "Sistema de Generación de Certificados". Se muestra en el pie y el título público. |
| `pdf_author` | texto ≤ 120 | Vacío equivale a "Certificate System". Se usa como `/Author` del PDF. |
| `certificate_email_subject` | texto ≤ 150 | Obligatorio. Sin saltos de línea. |
| `certificate_email_body` | texto | Obligatorio. Debe incluir `{verification_url}`; admite `{entity_name}` y `{full_name}`, sin conversiones ni formatos. |
| `contact_email`, `contact_phone`, `website`, `address` | texto ≤ 254 / 30 / 200 / 200 | Opcionales (RN-25.12). Vacío = no se muestra en el pie del correo. `website` debe empezar por `http://` o `https://`.
| `signed_order_required` | booleano | Por defecto `false`. Si es `true`, emitir exige una orden de emisión autorizada (RN-26.1). Ver [[conceptos/firma-digital-dnie]]. |
| `created_at`, `updated_at` | fechas | De `TimeStampedModel`. |

## Reglas

- Sin fila, la aplicación usa valores neutros (`InstitutionIdentity()`).
- Los errores de validación son `DomainError` con código en inglés y mensaje en español; la API los responde como 400 `application/problem+json`.
- El autor cambia el hash de un re-render, no el de un certificado ya emitido (RN-25.8).
- Los datos de contacto aparecen en el pie del correo de certificado (RN-25.13), igual en el envío y en la vista previa.
- Solo el nombre de la entidad sale en la API pública (`GET /public/institution-settings`).

## Operaciones

- Administración: `GET` y `PUT` `/institution-settings`, y `POST` `/institution-settings/preview` (vista previa del correo), en `/admin/settings/institution`.
- Pública: `GET /public/institution-settings`, solo `entity_name`.

## Relacionado
- [[entidades/theme-settings]] (color y logo, misma pantalla)
- [[conceptos/branding-y-tema]] · [[conceptos/envio-de-email]] · [[conceptos/emision-por-lote]]
- [[fuentes/adr-indice]] (ADR-025) · [[fuentes/requisitos-funcionales]] (RF-25)
