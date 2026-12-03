---
title: "Verificación pública de certificados"
type: concepto
tags: [verificacion, publico, dni, qr, descarga]
source: ["docs/spec/02-use-cases.md", "backend/apps/application/verification/service.py", "backend/apps/api/views/public.py", "frontend/app/verify/[token]/page.tsx", "frontend/components/public/home-search.tsx"]
---

# Verificación pública de certificados

Cualquier persona, **sin iniciar sesión**, puede comprobar si un certificado es
válido. Hay dos vías (US-05 y US-06), y ambas registran una entrada de auditoría.

## Por DNI (US-05, RF-11)

1. El usuario escribe el DNI en la home `/` (buscador `home-search`).
2. Se aplica rate limit por IP y por DNI ([[conceptos/anti-enumeracion-y-rate-limit]]).
3. Se valida el formato del DNI (no se valida contra RENIEC; WON'T-10).
4. Se busca la `Person`. Si existe, se listan **todos** sus certificados, emitidos o revocados.
5. Cada resultado es un `CertificateSummary` con: nombre del tipo, `certificate_code`, `issued_at`, `status` (`issued`/`revoked`) y `token`.
6. Se registra `AuditLog(action="verify_by_dni")`.

La respuesta es uniforme: un DNI sin certificados devuelve la misma forma que uno inexistente.

## Por QR o token (US-06, RF-12)

1. El QR abre `/verify/{token}`.
2. `GET /public/verify/{token}` devuelve la `CertificateView`: tipo, estado y fecha. No devuelve DNI, nombre ni email.
3. `scan_count` se incrementa y se registra en auditoría.
4. Si el certificado está revocado, la vista lo muestra como revocado con su motivo.

## Descarga (RF-15)

`GET /public/certificates/{token}/download` entrega el PDF guardado. La descarga usa
el mismo token: no hay identificadores secuenciales.

## Qué no se expone (RNF-06, RNF-24)

Campos prohibidos en la respuesta pública: `dni`, `full_name`, `email`, `row_data`,
`data_snapshot`. La respuesta se arma campo por campo, nunca serializando el modelo.

## Rendimiento
Metas en [[fuentes/rendimiento]] (RNF-02).

## Relacionado
- [[conceptos/token-qr-opaco]] · [[conceptos/anti-enumeracion-y-rate-limit]] · [[conceptos/auditoria]]
- [[entidades/verificador-publico]] · [[sintesis/flujos-end-to-end]]
