---
title: "Modelo de datos"
type: sintesis
tags: [modelo, base-de-datos, er, postgresql, relaciones]
source: ["backend/apps/persistence/models/", "backend/apps/persistence/migrations/", "docs/diagrams/er-v3.puml", "docs/diagrams/class-v3.puml"]
---

# Modelo de datos

PostgreSQL 15 con 20 tablas de modelo (más la secuencia). Todas las tablas nuevas
usan UUID v7 como clave, salvo `certificate_type_sequence` (clave `year`) y
`email_settings`/`theme_settings` (singletons con `id = 1`). Las migraciones van de
`0001_initial` a `0013_themesettings`.

## Diagrama de relaciones

```mermaid
erDiagram
  CERTIFICATE_TYPE ||--o{ FIELD_DEFINITION : declara
  CERTIFICATE_TYPE ||--o{ TEMPLATE : usa
  CERTIFICATE_TYPE ||--o{ ENROLLMENT : emite
  CERTIFICATE_TYPE |o--o| TEMPLATE_VERSION : active_version
  TEMPLATE ||--o{ TEMPLATE_VERSION : versiona
  TEMPLATE_VERSION ||--o{ FIELD_PLACEMENT : contiene
  TEMPLATE_VERSION ||--o{ IMAGE_PLACEMENT : contiene
  FIELD_DEFINITION ||--o{ FIELD_PLACEMENT : ubica
  FIELD_PLACEMENT ||--|| PARAGRAPH_FORMAT : formatea
  ASSET ||--o{ IMAGE_PLACEMENT : dibuja
  ASSET |o--o| THEME_SETTINGS : logo
  ENROLLMENT ||--o{ ENROLLMENT_BATCH : carga
  ENROLLMENT ||--o{ PERSON_ENROLLMENT : incluye
  PERSON |o--o{ PERSON_ENROLLMENT : participa
  ENROLLMENT_BATCH |o--o{ PERSON_ENROLLMENT : origen
  PERSON_ENROLLMENT |o--o| CERTIFICATE : produce
  TEMPLATE_VERSION ||--o{ CERTIFICATE : usada_en
  CERTIFICATE |o--o| CERTIFICATE_REVOCATION : revoca
  CERTIFICATE |o--|| VERIFICATION_TOKEN : identifica
  CERTIFICATE ||--o{ EMAIL_LOG : registra
```

## Tablas

| Entidad | Tabla | Clave | Página |
|---|---|---|---|
| `Person` | `person` | UUID; `dni` único | [[entidades/person]] |
| `CertificateType` | `certificate_type` | UUID; `code` único | [[entidades/certificate-type]] |
| `CertificateTypeSequence` | `certificate_type_sequence` | `year` | [[entidades/certificate-type-sequence]] |
| `FieldDefinition` | `field_definition` | UUID; `(certificate_type, key)` único | [[entidades/field-definition]] |
| `Template` | `template` | UUID | [[entidades/template]] |
| `TemplateVersion` | `template_version` | UUID; `(template, version)` único | [[entidades/template-version]] |
| `FieldPlacement` | `field_placement` | UUID; `CHECK` de ratios | [[entidades/field-placement]] |
| `ImagePlacement` | `image_placement` | UUID; `CHECK` de ratios | [[entidades/image-placement]] |
| `ParagraphFormat` | `paragraph_format` | UUID; 1:1 con placement | [[entidades/paragraph-format]] |
| `Asset` | `asset` | UUID | [[entidades/asset]] |
| `Enrollment` | `enrollment` | UUID | [[entidades/enrollment]] |
| `EnrollmentBatch` | `enrollment_batch` | UUID; `file_sha256` indexado | [[entidades/enrollment-batch]] |
| `PersonEnrollment` | `person_enrollment` | UUID; unicidad parcial | [[entidades/person-enrollment]] |
| `Certificate` | (tabla `certificate`) | UUID; 1:1 con inscripción | [[entidades/certificate]] |
| `CertificateRevocation` | `certificate_revocation` | UUID; 1:1 con certificado | [[entidades/certificate-revocation]] |
| `Signer` | `signer` | UUID; `dni` único | [[entidades/signer]] |
| `IssuanceOrder` | `issuance_order` | UUID; `code` único; inmutable por trigger | [[entidades/issuance-order]] |
| `OrderSlot` | `order_slot` | UUID; `(order, number)` único | [[entidades/order-slot]] |
| `OrderLeaf` | `order_leaf` | UUID; `(order, leaf_index)` y `(order, person_enrollment)` únicos; inmutable por trigger | [[entidades/order-leaf]] |
| `OrderSignature` | `order_signature` | UUID; solo inserción | [[entidades/order-signature]] |
| `VerificationToken` | `verification_token` | UUID; `token` único | [[entidades/verification-token]] |
| `EmailLog` | `email_log` | UUID; insert-only | [[entidades/email-log]] |
| `EmailSettings` | `email_settings` | `id = 1` | [[entidades/email-settings]] |
| `ThemeSettings` | `theme_settings` | `id = 1` | [[entidades/theme-settings]] |
| `AuditLog` | `audit_log` | UUID; `created_at` indexado | [[entidades/audit-log]] |

## Triggers y restricciones de base de datos

- **INV-01 / placements inmutables**: `trg_field_placement_immutable`, `trg_image_placement_immutable`, `trg_paragraph_format_immutable` (migración `0002`). Error `immutable_after_publish`.
- **INV-10 / EmailLog**: trigger de insert-only (migración `0010`).
- **INV-12 y singletons**: `ck_email_settings_singleton`, `ck_theme_settings_singleton`.
- **INV-03**: `CHECK` de ratios en placements.
- **INV-04**: `uniq_enrollment_person_not_skipped`.

## Datos semiestructurados

JSONB para `Certificate.data_snapshot`, `PersonEnrollment.row_data` y `AuditLog.metadata`
(ADR-023). La forma está en [[fuentes/esquemas-json]].

## Relacionado
- [[sintesis/maquinas-de-estado]] · [[conceptos/arquitectura-en-capas]] · [[fuentes/glosario-canonico]]
