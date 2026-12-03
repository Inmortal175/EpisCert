---
title: "Token QR opaco y verificable"
type: concepto
tags: [qr, token, verificacion, seguridad, privacidad]
source: ["docs/adr/ADR-004-opaque-qr-token.md", "docs/adr/ADR-016-qr-placement-asset-kind.md", "docs/spec/01-invariants.md", "backend/apps/domain/qr/token.py", "backend/apps/domain/qr/generator.py"]
---

# Token QR opaco y verificable

Cada certificado lleva un QR que apunta a `/verify/{token}`. El token es **opaco**:
no contiene ni el DNI ni ningún dato del titular, y no está firmado (ADR-004).
Quien escanea el QR ve el certificado, pero el QR por sí solo no revela a la persona.

## Generación

- `secrets.token_urlsafe(32)`: CSPRNG con ≥ 256 bits de entropía, que produce
  ≥ 43 caracteres (INV-07).
- El token se guarda en `VerificationToken.token` con `UNIQUE` e índice.
- La relación es 1:1 con `Certificate`. Nunca se reutiliza.
- `expires_at` es opcional; `scan_count` lleva cuántas veces se consultó.

## Dónde aparece el QR en el PDF (ADR-016)

El QR no tiene un tipo de placement propio. Es un `ImagePlacement` cuyo `asset.kind`
es `qr` (`AssetKind.QR`). `IssuanceService` localiza ese placement y superpone la
imagen generada por `QrGenerator` (`domain/qr/generator.py`). Por eso la plantilla
decide dónde va el QR y la plantilla es la única fuente de esa posición.

## Verificación

- `GET /public/verify/{token}` devuelve el estado del certificado sin PII.
- `GET /public/certificates/{token}/download` descarga el PDF.
- La página `/verify/[token]` muestra el resultado; el `route.ts` en `/verify` redirige a `/`.

Detalle del flujo en [[conceptos/verificacion-publica]].

## Relacionado
- [[entidades/verification-token]] · [[entidades/certificate]]
- [[conceptos/emision-por-lote]] · [[conceptos/anti-enumeracion-y-rate-limit]]
- [[fuentes/invariantes]] (INV-07)
