---
title: "Casos de uso (US-01 a US-10)"
type: fuente
tags: [casos-de-uso, historias-de-usuario, flujos]
source: ["docs/spec/02-use-cases.md"]
---

# Casos de uso y historias de usuario

Fuente: `docs/spec/02-use-cases.md`. Cada historia de usuario (US) tiene
precondición, flujo principal, flujos alternos, postcondición, criterios de
aceptación en Gherkin (`# language: es`) y trazabilidad a RF e invariantes.

| US | Historia | Actor | Páginas de la wiki |
|---|---|---|---|
| US-01 | Cargar Excel de participantes | Administrador | [[conceptos/carga-de-participantes-excel]] |
| US-02 | Diseñar y versionar plantilla | Administrador | [[conceptos/versionado-de-plantillas]] |
| US-03 | Publicar versión de plantilla | Administrador | [[conceptos/versionado-de-plantillas]] |
| US-04 | Emitir certificados por lote | Administrador | [[conceptos/emision-por-lote]] |
| US-05 | Verificar certificados por DNI | Verificador público | [[conceptos/verificacion-publica]] |
| US-06 | Verificar certificado por QR | Verificador público | [[conceptos/verificacion-publica]] |
| US-07 | Revocar certificado | Administrador | [[conceptos/revocacion]] |
| US-08 | Consultar auditoría | Administrador | [[conceptos/auditoria]] |
| US-09 | Gestionar tipos de certificado | Administrador | [[entidades/certificate-type]] |
| US-10 | Enviar certificados por email | Administrador | [[conceptos/envio-de-email]] |

## Flujos principales resumidos

**US-04 (emisión por lote).** Guards: el `Enrollment` está en `ready`, existe una
`TemplateVersion` publicada para el tipo y hay al menos una `PersonEnrollment`
`pending`. Luego el estado pasa a `issuing` y se itera sobre las inscripciones
pendientes: snapshot, render, hash, `Certificate`, `VerificationToken`, QR, marca
`issued`, `AuditLog`. Al final se devuelve `{ issued, errors, skipped }`. Detalle en
[[sintesis/flujos-end-to-end]].

**US-05 (verificación por DNI).** Rate limit por IP y por DNI, validación de
formato, búsqueda de `Person`, lista de `Certificate` con `is_revoked` derivado
(existencia de `CertificateRevocation`). Devuelve `CertificateSummary` sin PII y
registra `AuditLog(action="verify_by_dni")`.

## Nota
Las referencias `UC-01..UC-09` de la matriz de trazabilidad (Parte D de
`03-requirements.md`) apuntan a casos de uso que se agrupan por las historias
US-NN de esta fuente.

## Relacionado
- [[fuentes/requisitos-funcionales]] — RF que cada US satisface.
- [[sintesis/referencia-api]] — endpoints que ejecutan cada flujo.
