---
title: "Invariantes del sistema"
type: fuente
tags: [invariantes, reglas-de-negocio, base-de-datos]
source: ["docs/spec/01-invariants.md"]
---

# Invariantes del sistema (INV-01 a INV-14)

Fuente: `docs/spec/01-invariants.md`. Cada invariante es una regla que **debe
cumplirse siempre**, y se hace cumplir en la base de datos, en el dominio o en
ambos. El resumen de la fuente marca el estado de cada una.

| ID | Regla | Cómo se hace cumplir |
|---|---|---|
| INV-01 | Una `TemplateVersion` publicada es inmutable | Trigger de base de datos + dominio. Ver [[conceptos/versionado-de-plantillas]]. |
| INV-02 | **OBSOLETA**: coherencia de `certificate_type_id` en `Certificate` | No aplica. Se conserva el ID para no reutilizarlo. |
| INV-03 | Los ratios de placement son válidos (0 ≤ ratio, `x + w ≤ 1`, `y + h ≤ 1`) | `CHECK` en base + validador de dominio. Ver [[conceptos/coordenadas-relativas]]. |
| INV-04 | Una `PersonEnrollment` por par (`Enrollment`, `Person`) | `UNIQUE` parcial (excluye `skipped`). Ver [[conceptos/carga-de-participantes-excel]]. |
| INV-05 | `Person` única por DNI (upsert) | `UNIQUE` en base + `PersonResolver`. |
| INV-06 | El `Certificate` nace de una `PersonEnrollment` `pending` y es idempotente | `UNIQUE` + servicio de emisión. Ver [[conceptos/emision-por-lote]]. |
| INV-07 | `VerificationToken` opaco y único (≥ 32 bytes de entropía) | `UNIQUE` + generador. Ver [[conceptos/token-qr-opaco]]. |
| INV-08 | `data_snapshot` autodescriptivo | Servicio + prueba. Ver [[conceptos/snapshot-congelado]]. |
| INV-09 | Coherencia de tipos entre `FieldPlacement`, plantilla y tipo de certificado | Trigger de base de datos + validador. |
| INV-10 | `EmailLog` es inmutable (insert-only) | Trigger + repositorio sin updates. Ver [[conceptos/envio-de-email]]. |
| INV-11 | `CertificateType.code` único y autogenerado | `UNIQUE` + secuencia por año. Ver [[conceptos/codigos-autogenerados]]. |
| INV-12 | `EmailSettings` es singleton con credencial cifrada | `UNIQUE`/`CHECK` (`id = 1`) + cifrado Fernet. Ver [[conceptos/cifrado-de-credenciales]]. |
| INV-13 | Tema visual único, con color válido y legible | `CHECK` (`id = 1`) + validador. Ver [[conceptos/branding-y-tema]]. |
| INV-14 | `AuditLog` es inmutable | Trigger de base de datos. Ver [[conceptos/auditoria]]. |

## Notas de lectura

- Cada invariante tiene una sección con `# language: es` (Gherkin en español) que
  describe el escenario de prueba. La trazabilidad de INV-NN aparece en
  [[fuentes/matriz-trazabilidad]].
- INV-02 queda como "obsoleta" en la fuente; la wiki la marca igual para que el
  número no se reutilice.

## Relacionado
- [[fuentes/requisitos-funcionales]] — RF que sostienen estas reglas.
- [[sintesis/maquinas-de-estado]] — transiciones que protegen INV-01 y INV-06.
