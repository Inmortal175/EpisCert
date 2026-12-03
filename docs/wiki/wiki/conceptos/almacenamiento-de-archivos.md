---
title: "Almacenamiento de archivos (StorageAdapter)"
type: concepto
tags: [storage, filesystem, s3, puerto, adaptador, media]
source: ["docs/adr/ADR-006-storage-adapter.md", "backend/apps/domain/storage/base.py", "backend/apps/infrastructure/storage/filesystem.py", "backend/config/settings/base.py"]
---

# Almacenamiento de archivos (StorageAdapter)

Los PDFs de plantillas, los certificados emitidos y los assets (firmas, sellos, logos,
QR) se guardan detrás de un **puerto** de dominio, `StorageAdapter`
(`backend/apps/domain/storage/base.py`). Así el dominio no sabe si el archivo está en
disco o en la nube (ADR-006).

## Adaptadores

| Adaptador | Ubicación | Estado |
|---|---|---|
| `LocalFilesystemStorage` | `backend/apps/infrastructure/storage/filesystem.py` | **Implementado.** Es el único adaptador en el código. |
| S3 | previsto por ADR-006 para producción | **No implementado.** No hay código S3 en `backend/apps/`. |

Selección por variable de entorno: `STORAGE_BACKEND` (por defecto `filesystem`) y
`STORAGE_ROOT` (por defecto `backend/media`). En pruebas, `storage_tmp` redirige la raíz
a una carpeta temporal.

## Estructura en disco

```
backend/media/
|-- templates/<template_version_id>/v<N>.pdf   PDF base de cada versión
|-- certificates/<certificate_id>.pdf          certificado emitido
`-- assets/<kind>/<sha256>.<ext>               firmas, sellos, logos, QR
```

Los assets se identifican por su SHA-256 (`Asset.sha256`), así que el mismo archivo
no se duplica.

## Seguridad

- **Path traversal** (RNF-34): protegido en `LocalFilesystemStorage`; la prueba es
  `tests/unit/test_local_filesystem_storage.py`. La construcción exacta de rutas no se revisó línea a línea en esta pasada.
- **Validación de archivos subidos** (RNF-31, RNF-32): ver [[sintesis/seguridad-y-privacidad]].
- **Cifrado de PDFs sensibles** (RNF-36): no implementado en v1 (gap declarado).

## Relacionado
- [[entidades/asset]] · [[entidades/template-version]] · [[entidades/certificate]]
- [[conceptos/emision-por-lote]] · [[sintesis/configuracion-y-operacion]]
