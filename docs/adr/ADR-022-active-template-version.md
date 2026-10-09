# ADR-022 — Versión vigente explícita de plantilla (rollback sin duplicar)

**Estado**: Aceptado
**Fecha**: 2026-10-08
**Decisores**: Arquitecto, Producto
**Requisitos afectados**: RF-08 (RN-08.4, RN-08.5), RF-09, US-03, INV-01

---

## Contexto

Una `TemplateVersion` publicada es **inmutable** (INV-01), pero pueden quedar
**varias versiones publicadas** a la vez (publicar no despublica las
anteriores). La emisión resuelve la versión con
`get_published_for_certificate_type`, que ordenaba por `-version` (gana la de
mayor número).

Problemas:

1. **Ambigüedad**: si hay v1 y v2 publicadas, ¿cuál se usa? Sin una regla
   explícita, "la de mayor número" es implícita y no controlable.
2. **Sin rollback**: si una versión nueva "sale mal", no hay forma de volver a
   la anterior sin publicar otra (y no se puede editar la publicada).
3. **Duplicación**: clonar v1 en una v3 nueva duplica plantillas/almacenamiento
   para simplemente revertir.

## Decisión

**Separar `publicado` de `vigente`.**

- `published_at` sigue marcando la versión aprobada e **inmutable** (INV-01).
- Se añade `CertificateType.active_version` (FK nullable a `TemplateVersion`):
  la versión que **se usa al emitir**.
- **Publicar** una versión la marca como la vigente (activación automática).
- **Rollback**: `POST /template-versions/{id}/activate` mueve el puntero a una
  versión **ya publicada**; **no crea ni duplica** versiones.
- La vigencia es **por tipo de certificado** (coincide con cómo se emite).
- Compatibilidad: si `active_version` es nulo, se usa la publicada de mayor
  número (comportamiento previo).

La emisión (`get_published_for_certificate_type`) prioriza `active_version`
(validando que siga publicada) y, si no hay, cae al fallback.

## Opciones consideradas

- **Auto-despublicar la anterior al publicar**: simple, pero volver atrás exige
  "republicar" (rompe la inmutabilidad) y se pierde la vigente al instante.
- **Ordenar por `published_at`**: reactivar toca `published_at` (inmutable de
  facto) y da menos control.
- **Clonar la versión anterior en una nueva**: duplica datos/almacenamiento;
  descartado por el usuario.

## Consecuencias

### Positivas
- Rollback limpio y reversible sin duplicar.
- La versión que se usa para emitir es explícita y auditable
  (`AuditLog action="template_version_activated"`).
- Los certificados ya emitidos no cambian: conservan su
  `Certificate.template_version` y el `data_snapshot.template_version_id`.

### Negativas
- Estado adicional (publicado ≠ vigente) que la UI debe comunicar
  (badge "Vigente" + botón "Usar esta versión").
- Una migración y un endpoint nuevos.

## Implementación

- `CertificateType.active_version` + migración
  `0012_certificatetype_active_version`.
- `DjangoTemplateVersionRepository`: `get_published_for_certificate_type`
  (prioriza vigente) y `set_active_version`.
- `TemplateVersionService.publish` (activa) y `.activate` (rollback).
- Vista `TemplateVersionViewSet.activate`; `is_active` en el serializer;
  `version_not_published` → 409.
- Frontend: badge "Vigente" y botón "Usar esta versión" (con confirmación).
- Contrato `docs/api/openapi.yaml` + `frontend/lib/types.d.ts`.

## Referencias

- `docs/spec/03-requirements.md` — RF-08 (RN-08.4/5), RF-09.
- `docs/spec/02-use-cases.md` — US-03 (publicación y rollback).
- ADR-005 — compositores de render (no afectado).
- `docs/traceability/iterations.md` — Iteración 19.
