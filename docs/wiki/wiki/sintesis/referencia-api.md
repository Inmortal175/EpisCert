---
title: "Referencia de la API REST"
type: sintesis
tags: [api, rest, endpoints, referencia, rfc-7807]
source: ["docs/api/openapi.yaml", "backend/apps/api/urls.py", "docs/adr/ADR-012-rest-vs-graphql.md"]
---

# Referencia de la API REST

Base: `/api/v1`. La documentación interactiva (Swagger) está en `/api/v1/docs/`. El
contrato oficial es `docs/api/openapi.yaml` ([[fuentes/contrato-openapi]]). Las
rutas que empiezan con `/public/` no requieren sesión; las demás requieren la cookie
de administrador ([[conceptos/autenticacion-jwt]]). Los errores siguen RFC 7807
([[conceptos/errores-rfc-7807]]).

## Autenticación

| Endpoint | Uso |
|---|---|
| `/auth/login` | Inicia sesión y escribe las cookies. |
| `/auth/refresh` | Rota el refresh token. |
| `/auth/logout` | Cierra sesión. |
| `/auth/me` | Datos del administrador actual. |

## Tipos de certificado

| Endpoint | Uso |
|---|---|
| `/certificate-types` | Listar y crear. |
| `/certificate-types/{id}` | Ver (GET), editar (PATCH) y eliminar (DELETE). Ver la regla en [[entidades/certificate-type]]. |
| `/certificate-types/{id}/fields` | Listar campos (GET) y declarar uno nuevo (POST). |
| `/certificate-types/{id}/fields/{field_id}` | Editar (PATCH) o quitar (DELETE) un campo. |

## Promociones y participantes

| Endpoint | Uso |
|---|---|
| `/enrollments` | Listar y crear promociones. |
| `/enrollments/{id}` | Ver (GET) y actualizar (PATCH). |
| `/enrollments/{id}/template.xlsx` | Descargar la plantilla Excel de la promoción. |
| `/enrollments/{id}/upload` | Cargar el Excel de participantes. |
| `/enrollments/{id}/batches/{batch_id}/errors.csv` | Errores de una carga. |
| `/enrollments/{id}/participants` | Agregar participantes. |
| `/enrollments/{id}/mark-ready` | Marcar como lista. |
| `/enrollments/{id}/person-enrollments` | Listar inscripciones. |
| `/enrollments/{id}/person-enrollments/{person_enrollment_id}` | Editar una inscripción. |
| `/enrollments/{id}/person-enrollments/{person_enrollment_id}/retry` | Reintentar una inscripción con error (RF-16). |
| `/persons/{id}` | Ver y editar una persona. |

## Plantillas

| Endpoint | Uso |
|---|---|
| `/templates` | Listar y crear plantillas. |
| `/templates/{id}` | Ver (GET) y editar (PATCH). |
| `/templates/{id}/versions` | Listar y crear versiones (draft). |
| `/template-versions` | Listar versiones (GET). |
| `/template-versions/{id}` | Ver (GET) o eliminar (DELETE) una versión. |
| `/template-versions/{id}/placements` | Listar (GET) y crear (POST) placements. |
| `/template-versions/{id}/placements/{placement_id}` | Editar o borrar un placement. |
| `/template-versions/{id}/pdf` | Descargar el PDF base (GET). |
| `/template-versions/{id}/publish` | Publicar (inmutable, activa como vigente). |
| `/template-versions/{id}/activate` | Activar una versión publicada (rollback, ADR-022). |
| `/template-versions/{id}/preview` | Previsualizar con datos de prueba (RF-18). |

## Activos (imágenes)

| Endpoint | Uso |
|---|---|
| `/assets` | Listar y subir imágenes. |
| `/assets/qr` | Crear el asset QR (POST). |
| `/assets/{id}` | Metadatos. |
| `/assets/{id}/content` | Contenido binario. |

## Emisión, certificados y envío

| Endpoint | Uso |
|---|---|
| `/enrollments/{id}/issue` | Emitir el lote (RF-09). |
| `/enrollments/{id}/send-emails` | Enviar los certificados por email (RF-22). |
| `/certificates` | Listar certificados. |
| `/certificates/{id}` | Ver detalle. |
| `/certificates/{id}/download` | Descargar el PDF (admin). |
| `/certificates/{id}/revoke` | Revocar (RF-13). |

## Verificación pública (sin sesión)

| Endpoint | Uso |
|---|---|
| `/public/verify` | Buscar certificados por DNI (rate limit por IP y DNI). |
| `/public/verify/{token}` | Estado de un certificado por token o QR. |
| `/public/certificates/{token}/download` | Descargar el PDF por token. |
| `/public/certificates/{token}/order` | Descargar el PDF firmado de la orden (si es publicable). |

## Auditoría y correo

| Endpoint | Uso |
|---|---|
| `/audit-logs` | Listar con filtros (RF-17). |
| `/audit-logs/{id}` | Ver un registro. |
| `/email-settings` | Ver y guardar la configuración SMTP. |
| `/email-settings/test` | Probar la conexión. |
| `/email-logs` | Listar envíos. |
| `/email-logs/{id}` | Ver un envío. |

## Identidad institucional (RF-25)

| Endpoint | Método | Uso |
|---|---|---|
| `/institution-settings` | GET, PUT | Leer y guardar nombre, autor del PDF, datos de contacto (correo, teléfono, web, dirección) y textos del correo. Validación con 400 `application/problem+json`. |
| `/institution-settings/preview` | POST | HTML del correo de certificado con un borrador y datos de muestra. No guarda ni envía (RN-25.14). |
| `/public/institution-settings` | GET | Solo el nombre de la entidad (sin autenticación). |
| `/signers` | GET, POST | Firmantes autorizados a firmar órdenes: listar (activos o no) y registrar por DNI (INV-16). |
| `/signers/{dni}` | DELETE | Quita la autorización; conserva el historial de sus firmas. |
| `/issuance-orders` | GET, POST | Listar órdenes (filtro `enrollment_id`) y crear la orden de una promoción `ready` con 1 a 4 espacios de firma (RN-26.3, RN-26.16). |
| `/issuance-orders/{order_id}` | GET | Detalle con el estado derivado (`awaiting_signatures`, `authorized`, `void`), "n de N" y quién falta (RN-26.19). |
| `/issuance-orders/{order_id}/pdf` | GET | Descarga el PDF vigente de la orden (el último firmado o el inicial), con ETag. |
| `/issuance-orders/{order_id}/signatures` | POST | Importa el PDF firmado con DNIe (`multipart`, campo `file`); idempotente; rechaza con 400/403/409/413/422/503 según el motivo (RN-26.11, RN-26.12). |
| `/issuance-orders/{order_id}/void` | POST | Anula la orden con motivo obligatorio. |
| `/signing-settings` | GET, PUT | Ver o cambiar `signed_order_required`; desactivarlo siempre se permite (RN-26.2); audita el cambio. |

## Tema (branding)

Estos endpoints existen en `backend/apps/api/urls.py` pero **no están en el contrato OpenAPI**
([[sintesis/inconsistencias-detectadas]]).

| Endpoint | Método | Uso |
|---|---|---|
| `/theme-settings` | GET, PUT | Administrar color y logo. |
| `/public/theme-settings` | GET | Color para el layout. |
| `/public/theme-settings/logo` | GET | Logo público. |

## Totales

- **58 rutas** en `openapi.yaml`. Además, **3 de tema** existen en `urls.py` (runtime) y no están en el contrato.
- 24 páginas de frontend consumen estos endpoints ([[sintesis/mapa-frontend]]).

## Relacionado
- [[fuentes/adr-indice]] (ADR-012: REST en fase 1) · [[sintesis/flujos-end-to-end]]
