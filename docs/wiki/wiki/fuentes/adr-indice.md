---
title: "Índice de decisiones de arquitectura (ADR-001 a ADR-029)"
type: fuente
tags: [adr, decisiones, arquitectura, indice]
source: ["docs/adr/"]
---

# Índice de decisiones de arquitectura (ADR-001 a ADR-029)

Fuente: carpeta `docs/adr/` con 26 ADR. Cada uno tiene contexto, opciones
evaluadas, decisión, consecuencias y requisitos afectados. Esta página resume la
decisión de cada uno y enlaza la explicación en la wiki.

## Lenguaje, dominio y datos

| ADR | Decisión | Explicado en |
|---|---|---|
| ADR-001 | Código en inglés; UI, errores y docs en español latinoamericano (opción C). | [[conceptos/convenciones-de-idioma]] |
| ADR-002 | Placements con coordenadas relativas 0–1 y página 1-based. | [[conceptos/coordenadas-relativas]] |
| ADR-003 | `data_snapshot` JSONB autodescriptivo y congelado en `Certificate`; no se recalcula. | [[conceptos/snapshot-congelado]] |
| ADR-007 | Versionado de plantillas inmutable después de publicar (`published_at`). | [[conceptos/versionado-de-plantillas]] |
| ADR-014 | `PersonEnrollment.person` nullable para conservar filas no resueltas. | [[entidades/person-enrollment]] |
| ADR-015 | `UNIQUE` parcial en `PersonEnrollment` que excluye `skipped`. | [[entidades/person-enrollment]] |
| ADR-018 | UUID v7 para entidades nuevas (librería `uuid-utils`). | [[conceptos/identificadores-uuid-v7]] |
| ADR-019 | Código `CT-{YYYY}-{NNNN}` con tabla de secuencia por año. | [[conceptos/codigos-autogenerados]] |
| ADR-022 | Separar publicado (`published_at`) de vigente (`active_version`); rollback sin duplicar. | [[conceptos/versionado-de-plantillas]] |
| ADR-023 | Mantener PostgreSQL (JSONB para semiestructurado); buscador externo solo si hace falta. | [[sintesis/modelo-de-datos]] |

## Render, almacenamiento y emisión

| ADR | Decisión | Explicado en |
|---|---|---|
| ADR-004 | Token QR opaco con `secrets.token_urlsafe(32)`, no firmado y sin datos personales. | [[conceptos/token-qr-opaco]] |
| ADR-005 | Motor de render: ReportLab (dibujo) + pypdf (composición), tras la interfaz `PdfComposer`. | [[conceptos/motor-de-render-reportlab-pypdf]] |
| ADR-006 | `StorageAdapter`: filesystem en dev, S3 en prod. | [[conceptos/almacenamiento-de-archivos]] |
| ADR-008 | Emisión sincrónica en la fase 1; Celery en la fase 2 (activada por ADR-026). | [[conceptos/emision-por-lote]] |
| ADR-016 | QR como `ImagePlacement` cuyo `asset.kind == "qr"`. | [[conceptos/token-qr-opaco]] |

## Seguridad, autenticación y email

| ADR | Decisión | Explicado en |
|---|---|---|
| ADR-009 | Tokens JWT en cookies `httpOnly` + `Secure` + `SameSite=Strict`, separadas para access y refresh. | [[conceptos/autenticacion-jwt]] |
| ADR-010 | Access 15 min, refresh 7 días, rotación de refresh, detección de reuso, HS256. **Discrepancia**: la configuración usa 30 min. | [[conceptos/autenticacion-jwt]], [[sintesis/inconsistencias-detectadas]] |
| ADR-011 | Defensa en profundidad en endpoints públicos: rate limit (60/min por IP, 10/min por DNI), anti-enumeración, lista blanca de campos, auditoría. | [[conceptos/anti-enumeracion-y-rate-limit]] |
| ADR-020 | Email por Gmail SMTP con App Password; STARTTLS 587; timeout 30 s; 3 reintentos. | [[conceptos/envio-de-email]] |
| ADR-021 | Credenciales SMTP cifradas con Fernet (`DJANGO_FERNET_KEY`); `EmailSettings` singleton. | [[conceptos/cifrado-de-credenciales]] |

## Arquitectura de software y frontend

| ADR | Decisión | Explicado en |
|---|---|---|
| ADR-012 | REST en la fase 1, no GraphQL. | [[sintesis/referencia-api]] |
| ADR-013 | Clean Architecture con regla de dependencia hacia adentro; `lint-imports` la verifica. | [[conceptos/arquitectura-en-capas]] |
| ADR-017 | Proxy same-origin: el navegador llama a `/api/v1/*` y Next reenvía al backend. | [[conceptos/same-origin-proxy]] |
| ADR-024 | Branding (color + logo) con SSR inline en `layout.tsx`, timeout 300 ms y valor por defecto. Estado: Aceptado. | [[conceptos/branding-y-tema]] |
| ADR-025 | Identidad institucional (nombre, autor del PDF, asunto y cuerpo del correo) como singleton en base de datos, con valores neutros y sin variables de entorno. | [[entidades/institution-settings]] |
| ADR-026 | Celery (no Kafka) para lotes mayores que `ISSUANCE_ASYNC_THRESHOLD`, con `202` y avance en `GET /enrollments/{id}`; caché de verificación en Redis invalidado solo por cambios del administrador (clave HMAC, sin DNI en claro); `ETag`/`304` en descargas; los PDFs no van a Redis. | [[conceptos/emision-por-lote]] |
| ADR-027 | Orden de emisión firmada con DNIe 3.0 (de 1 a 4 firmas, árbol de Merkle, validación con la TSL de INDECOPI y OCSP/CRL de RENIEC) en vez de firmar cada certificado; el sello visual queda como respaldo; Firma Perú web y el agente local, bloqueados. | [[conceptos/firma-digital-dnie]] |
| ADR-028 | Cloudflare Queues como segundo adaptador de la cola de emisión (`ISSUANCE_QUEUE`), con lotes por trozos y un endpoint interno con secreto propio; Celery se mantiene para desarrollo y servidor propio. | [[conceptos/emision-por-lote]] |
| ADR-029 | (Propuesto) Cloudflare D1 como base de datos, con Django en Containers; la atomicidad sin transacciones interactivas está por validar. | [[conceptos/emision-por-lote]] |

## Notas
- ADR-024 cita RF-24, INV-13 y US-11, que **no están declarados** en la spec. Ver [[sintesis/inconsistencias-detectadas]].
- La metodología que exige estos ADR (SDD + TDD) está en [[conceptos/sdd-tdd-y-trazabilidad]].
