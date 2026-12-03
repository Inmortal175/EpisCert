# ADR-025: Identidad institucional en base de datos

**Estado**: Aceptado
**Fecha**: 2026-10-09
**Requisitos afectados**: RF-25, RF-22, RNF-03, ADR-024

## Contexto

El sistema tiene valores de una sola institución fijados en código: `FIXED_AUTHOR = "UNSCH"` en `backend/apps/domain/rendering/composers/metadata.py`, el asunto y el cuerpo del correo escritos a mano en `EmailSendingService.send_batch`, y el nombre de la entidad en el pie. Un despliegue para otra entidad exigiría cambiar código.

## Decisión

Singleton `InstitutionSettings` (`id = 1`, `CHECK`), editable desde `/admin/settings/institution` y con valores neutros por defecto, siguiendo el patrón de `EmailSettings` (ADR-021). La identidad visual (color y logo) se queda en `ThemeSettings` (ADR-024) y se edita en la misma pantalla.

## Consecuencias

- Un cambio de autor cambia el hash de un re-render, no el de un certificado ya emitido (RN-25.8).
- El dominio no lee la base de datos: la aplicación lee la identidad y la pasa a los composers (determinismo, RNF-03).
- El nombre de la entidad se expone públicamente solo en `GET /public/institution-settings`.

## Alternativa descartada

Variables de entorno (`ENTITY_NAME`, `PDF_AUTHOR`): exigen redespliegue, y el requisito es configurar desde la interfaz sin tocar código.
