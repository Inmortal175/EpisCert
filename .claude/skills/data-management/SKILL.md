---
name: data-management
description: Patrones de manejo de datos. Usalo para consultas de base de datos, migraciones, transformaciones de datos, importación de Excel y exportación.
---

# Manejo de datos

PostgreSQL 15 con JSONB para datos semiestructurados (ADR-023). La fuente de verdad del modelo está en `backend/apps/persistence/models/` y en `docs/wiki/wiki/sintesis/modelo-de-datos.md`.

## Consultas

- Filtra en la base, no en Python. Usa `select_related` / `prefetch_related` para relaciones que se leen en listados.
- Paginación obligatoria en listados (`apps/api/pagination.py`). Nunca devuelvas tablas completas.
- Lecturas públicas: consulta solo los campos de la lista blanca.
- Escrituras masivas: `bulk_create` / `bulk_update` dentro de una transacción.

## Migraciones

- Cambios de modelo: `make makemigrations`, luego revisa el archivo generado antes de `make migrate`.
- Migraciones de datos separadas de migraciones de esquema.
- Las restricciones de invariantes (CHECK, UNIQUE, triggers) van en migración, no solo en Python (INV-01, INV-03, INV-04).
- Nunca edites una migración ya aplicada en un entorno compartido; crea una nueva.

## Transformaciones

- Excel: parseo y validación en `apps/application/excel_ingestion/`; el archivo se identifica por SHA-256 para idempotencia (`EnrollmentBatch`).
- Snapshot de emisión: se construye una vez y es inmutable (`data_snapshot`, ADR-003). No lo recalcules desde datos vivos.
- Fechas: guarda en UTC; formatea en la capa de presentación (`date_format` de `ParagraphFormat`).

## Datos sensibles

- DNI, nombre y email son PII. No los registres en logs ni los devuelvas en endpoints públicos (RNF-06).
- Credenciales SMTP cifradas con Fernet (ADR-021).

## Verificación

- `make test-integration` para reglas de base de datos.
- Tras cambiar un esquema, revisa que `make verify` y las pruebas de invariantes sigan en verde.
