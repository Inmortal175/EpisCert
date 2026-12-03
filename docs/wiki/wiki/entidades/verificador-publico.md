---
title: "Verificador público (actor)"
type: actor
tags: [actor, publico, verificacion, anonimo]
source: ["docs/spec/02-use-cases.md", "docs/spec/03-requirements.md"]
---

# Verificador público (actor)

Cualquier persona que quiera comprobar un certificado. **No inicia sesión** y no tiene
cuenta. Llega por la home `/` (buscar por DNI) o por el QR (`/verify/{token}`).

## Qué puede hacer

- Buscar sus certificados por DNI (US-05, RF-11).
- Ver el estado de un certificado por token o QR (US-06, RF-12): emitido o revocado, con fecha y motivo.
- Descargar el PDF (RF-15).

## Qué NO puede ver

No ve su DNI en la respuesta, ni datos de otras personas, ni los datos del snapshot
(RNF-06). Su acceso se limita por IP y por DNI (RF-20) y cada consulta queda auditada
(RNF-25). Ver [[conceptos/anti-enumeracion-y-rate-limit]].

## Relacionado
- [[conceptos/verificacion-publica]] · [[entidades/administrador]] · [[sintesis/mapa-frontend]]
