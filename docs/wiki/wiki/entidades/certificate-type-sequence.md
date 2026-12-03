---
title: "CertificateTypeSequence (Secuencia de códigos)"
type: entidad
tags: [entidad, modelo, secuencia, codigo]
source: ["backend/apps/persistence/models/certificate_type_sequence.py", "docs/adr/ADR-019-code-autogeneration.md"]
---

# `CertificateTypeSequence` (Secuencia de códigos)

Contador por año que alimenta el código `CT-{YYYY}-{NNNN}` de `CertificateType`
(ADR-019, INV-11). Es un modelo auxiliar, sin UUID.

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `year` | entero, **clave primaria** | Año de creación del tipo, en UTC. |
| `last_value` | entero, por defecto `0` | Último número emitido ese año. |

Tabla: `certificate_type_sequence`.

## Uso

Al crear un `CertificateType`, el servicio incrementa `last_value` del año en curso y
forma el código. Usar una fila por año evita colisiones con altas simultáneas.

## Relacionado
- [[entidades/certificate-type]] · [[conceptos/codigos-autogenerados]]
