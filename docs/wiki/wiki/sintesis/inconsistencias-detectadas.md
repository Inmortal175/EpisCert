---
title: "Inconsistencias detectadas"
type: sintesis
tags: [inconsistencias, discrepancias, deuda, lint, hallazgos]
source: ["docs/adr/ADR-010-jwt-policy.md", "backend/config/settings/base.py", "docs/api/openapi.yaml", "backend/apps/api/urls.py", "docs/adr/ADR-024-branding-configuration-strategy.md", "docs/spec/05-backlog.md", "docs/spec/00-glossary.md"]
---

# Inconsistencias detectadas

Contradicciones entre fuentes, o entre una fuente y el código, encontradas al documentar.
Cada una tiene la evidencia verificada. Ninguna se corrigió en esta pasada: son hallazgos
para decidir. La wiki registra lo que el código hace hoy.

## Abiertas

### 1. Duración del access token (ADR-010 vs. configuración)

- **ADR-010** (sección Expiración): access token de **15 min**.
- **`backend/config/settings/base.py`**: `ACCESS_TOKEN_LIFETIME = timedelta(minutes=30)`.
- **Impacto**: la ventana de exposición de un token robado es el doble de la que decidió el ADR.
- **Decisión pendiente**: cambiar la configuración a 15 min o actualizar el ADR a 30 min.
- Páginas afectadas: [[conceptos/autenticacion-jwt]], [[fuentes/adr-indice]].

### Resueltas el 2026-12-08

- RF-24, INV-13 y US-11 (y US-12) ya están declarados en la spec.
- Los endpoints de tema están en `docs/api/openapi.yaml`.
- `prod.py` rechaza el arranque sin las claves obligatorias (T-237).
- `AuditLog` es inmutable por trigger (INV-14).

## Riesgos de implementación (no contradicciones)

- **ADR-006** prevé S3 en producción. El código solo tiene `LocalFilesystemStorage`. ([[conceptos/almacenamiento-de-archivos]])
- **ADR-010** describe blacklist en logout y revocación de refresh tokens por cambio de contraseña. No se verificaron en esta pasada. ([[conceptos/autenticacion-jwt]])

## Consistente (revisado y sin discrepancia)

- **ADR-008** quedó activado por ADR-026: el `worker` de Compose es obligatorio. Coherente.
- **ADR-009** dice cookies `httpOnly`. `backend/apps/api/authentication.py` y `views/auth.py` las usan. Coherente.
- **ADR-011** fija 60/min por IP y 10/min por DNI. Coinciden con `base.py`. Coherente.
- **ADR-022** fija el `active_version` como puntero. El modelo `CertificateType` lo tiene. Coherente.
- **Matriz**: el único `gap` declarado es RNF-36, y se documenta como tal. Coherente.

## Cómo se resuelve una inconsistencia

1. Decidir qué fuente manda (spec, ADR o código) con el equipo.
2. Corregir la fuente que está mal, con su prueba primero (SDD + TDD).
3. Actualizar esta página y registrar la decisión en `docs/wiki/log.md`.

## Relacionado
- [[sintesis/estado-del-proyecto]] · [[conceptos/sdd-tdd-y-trazabilidad]]
