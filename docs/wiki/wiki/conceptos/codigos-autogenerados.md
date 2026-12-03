---
title: "Códigos autogenerados (CT-AÑO-NNNN)"
type: concepto
tags: [codigo, secuencia, certificate-type, autogenerado]
source: ["docs/adr/ADR-019-code-autogeneration.md", "docs/spec/01-invariants.md", "IMPROVEMENTS.md", "backend/apps/persistence/models/certificate_type_sequence.py", "backend/apps/application/certificate_type/service.py"]
---

# Códigos autogenerados (CT-AÑO-NNNN)

Cada `CertificateType` recibe un código único y el sistema lo genera; el administrador
no lo escribe (INV-11, ADR-019). Formato: `CT-{YYYY}-{NNNN}`, por ejemplo `CT-2026-0001`.

## Cómo se genera

- Tabla `CertificateTypeSequence(year SMALLINT PRIMARY KEY, last_value INTEGER)`: un
  contador por año.
- `CertificateTypeService.create` incrementa `last_value` del año en curso y arma el código.
- El año es el **de creación** del `CertificateType`, en UTC.
- `CertificateType.code` tiene `UNIQUE` en base (`max_length=50`).

## Por qué una tabla de secuencia

Un `COUNT(*)` o un máximo podría dar dos veces el mismo número con dos altas simultáneas.
Incrementar una fila de la tabla dentro de la transacción evita esa colisión y reinicia
el conteo por año.

## Dónde se ve

- `certificate_code` es un campo de sistema del `data_snapshot` ([[conceptos/snapshot-congelado]]).
- En la verificación por DNI, cada resultado trae `certificate_code` y no trae datos personales ([[conceptos/verificacion-publica]]).

## Mejora relacionada
`IMPROVEMENTS.md` registra el cambio de UI que acompañó la generación automática (ver [[fuentes/readme-agents-y-mejoras]]).

## Relacionado
- [[entidades/certificate-type]] · [[entidades/certificate-type-sequence]]
- [[fuentes/invariantes]] (INV-11)
