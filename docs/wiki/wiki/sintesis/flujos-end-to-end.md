---
title: "Flujos de punta a punta"
type: sintesis
tags: [flujos, secuencia, administrador, verificacion, proceso]
source: ["docs/spec/02-use-cases.md", "docs/diagrams/seq-issuance.puml", "docs/diagrams/seq-verify-dni.puml", "docs/diagrams/seq-verify-qr.puml", "docs/diagrams/activity-template.puml"]
---

# Flujos de punta a punta

Cómo se recorre la aplicación de principio a fin. Cada paso enlaza la página que lo explica.

## Flujo 1: del tipo de certificado al envío

```mermaid
flowchart LR
  A[Crear tipo de certificado<br/>CT-AÑO-NNNN] --> B[Declarar campos<br/>FieldDefinition]
  B --> C[Crear plantilla y versión draft<br/>Template, TemplateVersion]
  C --> D[Colocar campos e imágenes<br/>FieldPlacement, ImagePlacement]
  D --> E[Publicar versión<br/>inmutable y vigente]
  E --> F[Crear promoción<br/>Enrollment draft]
  F --> G[Cargar Excel<br/>EnrollmentBatch y PersonEnrollment]
  G --> H[Marcar como lista<br/>ready]
  H --> I[Emitir lote<br/>snapshot, render, QR, hash]
  I --> J[Enviar por email<br/>EmailLog]
```

Pasos y reglas:

1. **Tipo de certificado** (US-09): [[entidades/certificate-type]], [[conceptos/codigos-autogenerados]].
2. **Campos** (RF-02): [[entidades/field-definition]]. Origen `person`, `enrollment`, `system` o `literal`.
3. **Plantilla** (US-02): [[conceptos/versionado-de-plantillas]]. El editor guarda cambios en draft; cada placement pasa por las validaciones de [[conceptos/coordenadas-relativas]].
4. **Publicación** (US-03, RF-08): la versión queda inmutable (INV-01) y pasa a ser la vigente del tipo (ADR-022).
5. **Promoción y Excel** (US-01, RF-03, RF-04): [[conceptos/carga-de-participantes-excel]].
6. **Lista** (RF-05): `POST /enrollments/{id}/mark-ready`. Ver [[sintesis/maquinas-de-estado]].
7. **Emisión** (US-04, RF-09): [[conceptos/emision-por-lote]]. Si una inscripción falla, queda en `error` y se puede reintentar (RF-16).
8. **Envío** (US-10, RF-22): [[conceptos/envio-de-email]].

## Flujo 2: verificación por DNI (público)

```mermaid
sequenceDiagram
  participant V as Verificador
  participant W as Home /
  participant API as /public/verify
  participant DB as Base de datos
  V->>W: escribe el DNI
  W->>API: GET /public/verify
  API->>API: rate limit por IP y por DNI
  API->>DB: busca Person y sus Certificate
  API->>DB: AuditLog verify_by_dni
  API-->>W: lista CertificateSummary sin PII
  W-->>V: muestra certificados emitidos o revocados
```

Detalle en [[conceptos/verificacion-publica]] y [[conceptos/anti-enumeracion-y-rate-limit]].

## Flujo 3: verificación por QR (público)

1. El QR abre `/verify/{token}`.
2. `GET /public/verify/{token}` valida el token, incrementa `scan_count` y audita la consulta.
3. Se muestra el estado. Si está revocado, se muestra también el motivo.
4. El botón de descarga llama a `GET /public/certificates/{token}/download`.

Ver [[conceptos/token-qr-opaco]].

## Flujo 4: revocación

1. El administrador abre `/admin/certificates/[id]` y confirma en `revoke-dialog`.
2. `POST /certificates/{id}/revoke` con el motivo.
3. Se crea `CertificateRevocation`. El certificado pasa a `revoked` de forma derivada.
4. Las verificaciones posteriores muestran el estado revocado. Ver [[conceptos/revocacion]].

## Flujo 5: acceso del administrador

`/login` → `POST /auth/login` (cookies `httpOnly`) → `GET /auth/me` al cargar el panel →
`POST /auth/refresh` cuando expira el access token. Cinco intentos fallidos bloquean
por IP y usuario durante 15 minutos ([[conceptos/autenticacion-jwt]]).

## Relacionado
- [[fuentes/casos-de-uso]] · [[sintesis/referencia-api]] · [[sintesis/mapa-frontend]]
