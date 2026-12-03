---
title: "Seguridad y privacidad"
type: sintesis
tags: [seguridad, privacidad, pii, iso-27001, riesgos]
source: ["docs/spec/03-requirements.md", "docs/adr/ADR-009-token-storage.md", "docs/adr/ADR-010-jwt-policy.md", "docs/adr/ADR-011-public-endpoint-defense.md", "docs/adr/ADR-021-smtp-credential-encryption.md", "backend/config/settings/base.py", "backend/config/settings/prod.py"]
---

# Seguridad y privacidad

Resumen de las medidas de seguridad, dónde están y qué queda abierto. El detalle de cada
requisito (RNF-05 a RNF-41) está en [[fuentes/requisitos-no-funcionales]].

## Datos personales (PII)

Son PII: `Person.dni`, `Person.full_name`, `Person.email`, `PersonEnrollment.row_data`
y `Certificate.data_snapshot` (contienen valores de la persona). La regla es que **ningún
endpoint público los devuelve** (RNF-06). La respuesta pública se arma campo por campo
([[conceptos/anti-enumeracion-y-rate-limit]]).

## Medidas por capa

| Capa | Medida | Página |
|---|---|---|
| Sesión | JWT en cookies `httpOnly`, `Secure`, `SameSite=Strict`. Sin tokens en `localStorage`. | [[conceptos/autenticacion-jwt]] |
| Sesión | Rotación de refresh tokens y detección de reuso. | [[conceptos/autenticacion-jwt]] |
| Fuerza bruta | Bloqueo por IP y usuario tras 5 intentos (15 min). | [[conceptos/autenticacion-jwt]] |
| Público | Rate limit por IP y por DNI. Anti-enumeración. Lista blanca de campos. | [[conceptos/anti-enumeracion-y-rate-limit]] |
| Tokens | Token QR opaco ≥ 256 bits, sin datos personales. | [[conceptos/token-qr-opaco]] |
| Credenciales | Contraseña SMTP cifrada con Fernet; write-only en la API. | [[conceptos/cifrado-de-credenciales]] |
| Archivos | Validación de PDFs (RNF-31) e imágenes (RNF-32); sanitización del Excel (RNF-33). | [[conceptos/carga-de-participantes-excel]] |
| Archivos | Protección contra path traversal (RNF-34), con prueba unitaria. | [[conceptos/almacenamiento-de-archivos]] |
| Trazabilidad | Auditoría de cada acción y de cada consulta pública (RNF-09, RNF-25). | [[conceptos/auditoria]] |
| Correo | Límite de envíos por minuto y por día (RNF-39). Registro insert-only (RNF-41). | [[conceptos/envio-de-email]] |
| Transporte | TLS en producción (`SECURE_SSL_REDIRECT`, HSTS 6 meses, cookies `Secure`). | [[sintesis/configuracion-y-operacion]] |
| Cabeceras | `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. | [[sintesis/configuracion-y-operacion]] |
| Cumplimiento | Mapeo ISO 27001 (RNF-20). | [[fuentes/cumplimiento-iso-27001]] |

## Riesgos abiertos (verificados en código)

1. **Valores por defecto inseguros**. `base.py` define `SECRET_KEY = "insecure-dev-key"` y
   una clave Fernet de desarrollo. `prod.py` **no** rechaza su uso si las variables faltan.
   Mitigación: definir `SECRET_KEY`, `JWT_SIGNING_KEY` y `DJANGO_FERNET_KEY` en el despliegue.
2. **Cifrado de PDFs sensibles no implementado** (RNF-36, gap declarado en la matriz).
3. **Duración del access token**: la configuración (30 min) es mayor que la de ADR-010 (15 min).
   Ver [[sintesis/inconsistencias-detectadas]].
4. **Inmutabilidad de `AuditLog`** no verificada con trigger. Ver [[conceptos/auditoria]].

## Relacionado
- [[fuentes/requisitos-no-funcionales]] · [[fuentes/adr-indice]] · [[sintesis/estado-del-proyecto]]
