---
title: "Arquitectura en capas (Clean Architecture)"
type: concepto
tags: [arquitectura, clean-architecture, capas, dependencias]
source: ["docs/adr/ADR-013-clean-architecture.md", "README.md", "AGENTS.md", "backend/apps/"]
---

# Arquitectura en capas (Clean Architecture)

El backend se organiza en cinco capas bajo `backend/apps/`. Las dependencias apuntan
**hacia adentro**: lo externo conoce lo interno, nunca al revés (ADR-013).

```
infrastructure  Django, DRF, Celery, adaptadores (storage, email, crypto)   ← lo más externo
     ↓
api             entrada HTTP: views, serializers, RFC 7807
persistence     salida: ORM Django + repositorios (único lugar con modelos)
     ↓
application     casos de uso (services). No importa Django models.
     ↓
domain          núcleo puro: reglas, validación, QR, render, puertos
```

## Reglas duras (AGENTS.md)

- `apps.domain` **no** importa django, rest_framework, celery, `apps.persistence`,
  `apps.infrastructure`, `apps.api` ni `apps.application`.
- `apps.application` **no** importa modelos de Django; usa interfaces de repositorio
  definidas en `apps/domain/repositories/`.
- `apps.persistence` implementa esas interfaces y es el único lugar con ORM.
- `apps.api` valida el request, llama a application y serializa la respuesta.

## Cómo se verifica

`lint-imports` (import-linter, configurado en `backend/.importlinter`) revisa los
contratos de capas en CI y en `make lint-imports`. La carpeta `backend/tests/architecture/`
contiene las pruebas de esas reglas (marker `architecture`). La iteración A dejó 4 contratos en verde.

## Dónde vive cada cosa

| Capa | Carpetas principales | Página de la wiki |
|---|---|---|
| domain | `domain/rendering/`, `domain/validation/`, `domain/qr/`, `domain/crypto/`, `domain/email/`, `domain/storage/`, `domain/repositories/` | [[sintesis/mapa-backend]] |
| application | `application/issuance/`, `application/enrollment/`, `application/excel_ingestion/`, `application/template_version/`, `application/revocation/`, `application/verification/`, `application/email_sending/`, `application/certificate_type/`, `application/audit/` | [[sintesis/mapa-backend]] |
| persistence | `persistence/models/`, `persistence/repositories/`, `persistence/migrations/` | [[sintesis/modelo-de-datos]] |
| api | `api/views/`, `api/serializers/`, `api/urls.py`, `api/exception_handler.py` | [[sintesis/referencia-api]] |
| infrastructure | `infrastructure/storage/`, `infrastructure/email/`, `infrastructure/crypto/` | [[conceptos/almacenamiento-de-archivos]] |

## Relacionado
- [[conceptos/errores-rfc-7807]] — cómo la capa api traduce errores de dominio.
- [[conceptos/sdd-tdd-y-trazabilidad]] — la metodología que acompaña la arquitectura.
