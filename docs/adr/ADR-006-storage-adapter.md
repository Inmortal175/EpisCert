# ADR-006 — Almacenamiento de PDFs: filesystem en dev, S3 en prod

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RF-06, RF-09, RF-15, RNF-14, RNF-34, RNF-36, RNF-37
**Controles ISO 27001**: A.8.24 (cifrado en reposo), A.8.28 (path traversal), A.8.10 (eliminación)

---

## Contexto

El sistema persiste varios binarios: el PDF de cada `TemplateVersion`, los
`Asset` (firma/sello/logo), el Excel de origen de cada `EnrollmentBatch` y
el PDF final de cada `Certificate`. Hay que decidir **dónde** y **cómo** se
almacenan.

Restricciones:

- En desarrollo se trabaja con Docker y sin credenciales de nube.
- En producción se requiere durabilidad, cifrado en reposo y escalado.
- RNF-14 exige portabilidad: cambiar de filesystem a S3 debe ser solo
  configuración, sin tocar código.
- RNF-34 exige prevenir *path traversal*: nunca construir rutas con el
  nombre de archivo del usuario.
- RNF-36 exige cifrado en reposo; RNF-37, política de retención.

El stack del proyecto ya fija: `StorageAdapter` (filesystem en dev, S3 en
prod) — `AGENTS.md`, y el diagrama `docs/diagrams/component.puml`
(`StorageAdapter (filesystem | S3)`).

## Opciones consideradas

### Opción A — Solo filesystem (volumen compartido)
- **Pro**: Simple; cero dependencias externas.
- **Contra**: Difícil de escalar y de respaldar fuera del host; sin
  durabilidad real ni cifrado gestionado en prod.
- **Veredicto**: ❌ Rechazada para producción.

### Opción B — S3 en todos los entornos (incluido dev)
- **Pro**: Un único camino de código; paridad dev/prod.
- **Contra**: Obliga a credenciales/nube o a levantar MinIO siempre en
  dev; fricciona el arranque local.
- **Veredicto**: ❌ Rechazada como predeterminada (MinIO queda como
  backend de CI, no como requisito de dev).

### Opción C — `StorageAdapter` con filesystem (dev) y S3 (prod)
- **Pro**: Cumple RNF-14: cambiar `STORAGE_BACKEND` no toca servicios.
- **Pro**: Dev arranca sin nube; prod usa almacenamiento duradero y
  cifrado.
- **Contra**: Dos implementaciones que mantener y testear.
- **Veredicto**: ✅ Aceptada.

### Opción D — Guardar los PDFs en la base de datos (bytea)
- **Pro**: Transaccionalidad con el resto del modelo.
- **Contra**: Infla la BD; backups y réplicas caros; mal encaje con CDN.
- **Veredicto**: ❌ Rechazada.

## Decisión

**Se adopta la Opción C.** Se define una interfaz `StorageAdapter` (puerto)
y dos implementaciones (adaptadores) en `apps/infrastructure/storage/`:

- **`LocalFilesystemStorage`** — dev (y CI sin S3): escribe bajo
  `MEDIA_ROOT`.
- **`S3Storage`** — prod: bucket compatible con S3 (AWS S3, MinIO,
  Backblaze), con cifrado en reposo (SSE) activado.

La selección es por variable de entorno `STORAGE_BACKEND=filesystem|s3`
(`config/settings/base.py`). Los servicios de `application` dependen solo
de la interfaz `StorageAdapter`, nunca de una implementación concreta
(DIP; ADR-013).

Las claves de objeto se generan con **UUIDs internos**, no con el nombre
del archivo subido (RNF-34):

```
templates/{template_version_id}/v{n}.pdf
assets/{asset_id}.{ext}
batches/{batch_id}.xlsx
certificates/{certificate_id}.pdf
```

El URI almacenado en el modelo (`pdf_uri`, `file_uri`, `uri`) incluye el
esquema (`file://…` o `s3://…`), de modo que el adaptador sabe resolverlo.

## Consecuencias

### Positivas
- Portabilidad real (RNF-14): el cambio de backend es configuración.
- Dev sin credenciales; prod con durabilidad y cifrado gestionado.
- Claves con UUID → sin *path traversal* ni colisiones (RNF-34).
- Cifrado en reposo en prod vía SSE (RNF-36).
- Compatible con CDN y con `Cache-Control: immutable` para PDFs emitidos
  (ver `docs/spec/04-performance.md`).
- `domain`/`application` no conocen el driver de storage (ADR-013).

### Negativas
- Dos implementaciones a testear; CI debe correr contra filesystem **y**
  contra MinIO para no divergir.
- El acceso a PDFs privados en prod requiere URL prefirmada o *streaming*
  por el backend (no exponer el bucket).
- Consistencia eventual de S3 puede afectar lecturas inmediatas tras
  escribir; el flujo debe tolerar/verificar.

### Neutras
- El esquema del URI (`file://`/`s3://`) es un detalle interno; los
  endpoints no lo exponen crudo al usuario.

## Implementación

- Interfaz `StorageAdapter` (Protocol/ABC) con operaciones:
  `save(key, data, content_type) -> uri`, `open(uri) -> bytes`,
  `exists(uri) -> bool`, `delete(uri) -> None`, y `url(uri)` para
  prefirmar/descargar.
- Implementaciones en `apps/infrastructure/storage/`:
  `LocalFilesystemStorage` y `S3Storage`.
- Configuración (`config/settings/base.py` + `.env`):
  `STORAGE_BACKEND`, `MEDIA_ROOT`, y (para S3) `AWS_STORAGE_BUCKET_NAME`,
  `AWS_S3_REGION_NAME`, credenciales vía entorno/rol (nunca hardcodeadas,
  RNF-28).
- Validación previa a guardar: PDF con magic bytes `%PDF-` y sin JS
  embebido (RNF-31); imágenes con re-encodeo (RNF-32); Excel con magic
  bytes `.xlsx` y sin macros, más tamaño máximo por archivo (RNF-33).
- Política de acceso por defecto: PDFs emitidos → URL prefirmada con TTL
  de 5 min (y cacheables en CDN por ser inmutables); `Asset` y Excel →
  *streaming* por el backend (nunca URL pública).
- Retención (RNF-37): Excel de origen eliminado tras 30 días; PDFs de
  `draft` tras 90 días; certificados y auditoría ≥ 5 años. El job de
  limpieza corre en Celery Beat (fase 2, ver ADR-008).
- CI: suite de storage parametrizada contra `LocalFilesystemStorage` y
  `S3Storage` (MinIO).

## Referencias

- `docs/spec/03-requirements.md` — RNF-14, RNF-34, RNF-36, RNF-37; RF-06, RF-09, RF-15.
- `docs/spec/04-performance.md` — caché de PDFs emitidos, CDN.
- `AGENTS.md` — stack: "Storage: `StorageAdapter` (filesystem en dev, S3 en prod)".
- `docs/diagrams/component.puml` — `StorageAdapter (filesystem | S3)`.
- `docs/diagrams/deployment.puml` — volumen `/media`, Object Storage externo, backups.
- `docs/diagrams/seq-issuance.puml` — `Storage.save/get` durante la emisión.
- ADR-013 — storage como adaptador de `infrastructure` tras un puerto.
