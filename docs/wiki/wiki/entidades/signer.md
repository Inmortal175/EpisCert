---
title: "Signer (Firmante)"
type: entidad
tags: [entidad, modelo, firma, dnie, rf-26]
source: ["backend/apps/persistence/models/signer.py", "docs/spec/01-invariants.md", "backend/apps/persistence/repositories/signer.py"]
---

# `Signer` (Firmante)

Persona autorizada a firmar órdenes de emisión con su DNI electrónico (RF-26, INV-16).

## Campos

| Campo | Tipo | Notas |
|---|---|---|
| `dni` | texto de 8 | Único; `CHECK` de 8 dígitos en la base de datos. |
| `full_name` | texto ≤ 200 | Nombre del firmante. |
| `certificate_fingerprint` | texto, opcional | SHA-256 en hex minúscula. Si existe, solo ese certificado puede firmar por esta persona. |
| `active` | booleano | Se desactiva en vez de borrarse para conservar el historial de sus firmas. |

## Reglas

- Un DNI se registra una sola vez (`signer_already_registered`).
- Un firmante desactivado deja de estar autorizado (`signer_not_authorized`).

## Relacionado
- [[conceptos/firma-digital-dnie]] · [[entidades/issuance-order]] · [[entidades/order-signature]]
