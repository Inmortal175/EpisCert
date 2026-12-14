# Índice de la wiki — Sistema de Generación de Certificados

Última actualización: 2026-10-09 | Total páginas: 73

Punto de entrada: [[sintesis/vision-general]]. Esquema: `CLAUDE.md`. Registro: `log.md`.

## Fuentes (15)

Resumen de cada fuente de la especificación, el código y la trazabilidad.

| Página | Resumen |
|---|---|
| [[fuentes/glosario-canonico]] | Términos del dominio, con lo que cada uno NO es. |
| [[fuentes/invariantes]] | INV-01 a INV-12: reglas que nunca pueden romperse. |
| [[fuentes/casos-de-uso]] | US-01 a US-10 con sus actores y flujos. |
| [[fuentes/requisitos-funcionales]] | RF-01 a RF-25 con la página que explica cada uno. |
| [[fuentes/requisitos-no-funcionales]] | RNF-01 a RNF-45 por categoría ISO 25010. |
| [[fuentes/rendimiento]] | Metas de rendimiento de emisión y verificación. |
| [[fuentes/backlog]] | Tareas T-NNN, iteraciones y estado. |
| [[fuentes/adr-indice]] | ADR-001 a ADR-027 con la decisión de cada uno. |
| [[fuentes/contrato-openapi]] | Contrato OpenAPI oficial y runtime, y sus comandos. |
| [[fuentes/diagramas]] | 17 diagramas PlantUML y a qué página corresponde cada uno. |
| [[fuentes/matriz-trazabilidad]] | Qué prueba cubre cada requisito; tipos de evidencia y gaps. |
| [[fuentes/registro-iteraciones]] | Historia de iteraciones con evidencia. |
| [[fuentes/readme-agents-y-mejoras]] | README, reglas de AGENTS.md y mejoras de tipos de certificado. |
| [[fuentes/esquemas-json]] | Esquemas JSON de snapshot, placement, formato, problema y fila. |
| [[fuentes/cumplimiento-iso-27001]] | Mapeo ISO 27001 (RNF-20). |

## Conceptos (24)

Reglas y mecanismos transversales. Cada uno explica el "por qué" y enlaza las entidades y endpoints.

| Página | Resumen |
|---|---|
| [[conceptos/arquitectura-en-capas]] | Clean Architecture: capas, reglas de dependencia y `lint-imports`. |
| [[conceptos/emision-por-lote]] | Cómo se emite un lote: guards, secuencia, idempotencia y reintentos. |
| [[conceptos/snapshot-congelado]] | `data_snapshot`: qué guarda y por qué los certificados no cambian. |
| [[conceptos/renderizado-determinista]] | Mismo input, mismo PDF byte a byte: fuentes, orden y composers. |
| [[conceptos/versionado-de-plantillas]] | Draft, publicada, vigente y rollback. |
| [[conceptos/coordenadas-relativas]] | Placements en ratios 0–1 y sus restricciones. |
| [[conceptos/token-qr-opaco]] | Token QR sin datos personales y cómo aparece en el PDF. |
| [[conceptos/verificacion-publica]] | Verificación por DNI, por QR y descarga, sin iniciar sesión. |
| [[conceptos/anti-enumeracion-y-rate-limit]] | Cuatro capas de defensa de los endpoints públicos. |
| [[conceptos/revocacion]] | Revocar sin borrar; estado derivado. |
| [[conceptos/autenticacion-jwt]] | Cookies httpOnly, rotación de refresh y bloqueo por intentos. |
| [[conceptos/carga-de-participantes-excel]] | Ingesta del Excel, dedupe, filas sin persona y errores. |
| [[conceptos/codigos-autogenerados]] | `CT-AÑO-NNNN` y la secuencia por año. |
| [[conceptos/envio-de-email]] | Envío por SMTP, límites y registro inmutable. |
| [[conceptos/cifrado-de-credenciales]] | Fernet para la contraseña SMTP y el riesgo de la clave por defecto. |
| [[conceptos/almacenamiento-de-archivos]] | `StorageAdapter`, filesystem y la ausencia de S3. |
| [[conceptos/branding-y-tema]] | Color y logo con SSR inline (ADR-024). |
| [[conceptos/auditoria]] | Qué se audita, consulta y pendientes de inmutabilidad. |
| [[conceptos/firma-digital-dnie]] | Orden de emisión firmada con DNIe: flujo, reglas de 1 a 4 firmas y validación. |
| [[conceptos/errores-rfc-7807]] | Formato de error, `DomainError` y códigos. |
| [[conceptos/identificadores-uuid-v7]] | UUID v7 para entidades nuevas y IDs no secuenciales. |
| [[conceptos/same-origin-proxy]] | El navegador llama a `/api/v1` en su origen; Next reenvía. |
| [[conceptos/motor-de-render-reportlab-pypdf]] | ReportLab dibuja, pypdf compone; dos composers. |
| [[conceptos/convenciones-de-idioma]] | Código en inglés, UI y docs en español. |
| [[conceptos/sdd-tdd-y-trazabilidad]] | Ciclo SDD + TDD y cómo se engancha la trazabilidad. |

## Entidades (23)

Un archivo por modelo ORM (20) y por actor (2).

### Modelos del dominio

| Página | Modelo |
|---|---|
| [[entidades/person]] | `Person`: identidad por DNI. |
| [[entidades/certificate-type]] | `CertificateType`: tipo de certificado con código autogenerado. |
| [[entidades/certificate-type-sequence]] | `CertificateTypeSequence`: contador por año. |
| [[entidades/field-definition]] | `FieldDefinition`: campo declarado y su fuente. |
| [[entidades/template]] | `Template`: agrupador de versiones. |
| [[entidades/template-version]] | `TemplateVersion`: PDF con placements; draft o publicada. |
| [[entidades/field-placement]] | `FieldPlacement`: posición de un campo. |
| [[entidades/image-placement]] | `ImagePlacement`: posición de una imagen (incluye el QR). |
| [[entidades/paragraph-format]] | `ParagraphFormat`: formato de texto de un campo. |
| [[entidades/asset]] | `Asset`: firma, sello, logo o QR. |
| [[entidades/enrollment]] | `Enrollment`: promoción con estados. |
| [[entidades/enrollment-batch]] | `EnrollmentBatch`: una carga de Excel. |
| [[entidades/person-enrollment]] | `PersonEnrollment`: inscripción y unidad de emisión. |
| [[entidades/certificate]] | `Certificate`: PDF emitido con snapshot y hash. |
| [[entidades/certificate-revocation]] | `CertificateRevocation`: define el estado revocado. |
| [[entidades/signer]] | `Signer`: firmante autorizado con DNIe. |
| [[entidades/issuance-order]] | `IssuanceOrder`: orden de emisión firmada, con raíz de Merkle. |
| [[entidades/order-slot]] | `OrderSlot`: espacio de firma de una orden. |
| [[entidades/order-leaf]] | `OrderLeaf`: hoja comprometida de una orden (verificación por fila). |
| [[entidades/order-signature]] | `OrderSignature`: firma importada y verificada (solo inserción). |
| [[entidades/verification-token]] | `VerificationToken`: token opaco del QR. |
| [[entidades/email-log]] | `EmailLog`: registro insert-only de envíos. |
| [[entidades/email-settings]] | `EmailSettings`: configuración SMTP singleton. |
| [[entidades/revoked-session]] | Sesiones cerradas del administrador. |
| [[entidades/theme-settings]] | `ThemeSettings`: color y logo singleton. |
| [[entidades/institution-settings]] | `InstitutionSettings`: nombre, autor del PDF y textos del correo (singleton, RF-25). |
| [[entidades/audit-log]] | `AuditLog`: registro de auditoría. |

### Actores

| Página | Actor |
|---|---|
| [[entidades/administrador]] | Administrador: único rol con sesión. |
| [[entidades/verificador-publico]] | Verificador público: consulta sin sesión. |

## Síntesis (11)

Mapas, flujos, referencias y estado. Para entender la aplicación de una vez, empezar por la visión general.

| Página | Resumen |
|---|---|
| [[sintesis/vision-general]] | Qué es la aplicación, ruta del administrador y dónde empezar. |
| [[sintesis/mapa-backend]] | Módulos por capa, servicios y adaptadores. |
| [[sintesis/mapa-frontend]] | Las 23 rutas de página, el editor y la capa de datos. |
| [[sintesis/referencia-api]] | Todos los endpoints agrupados por función. |
| [[sintesis/flujos-end-to-end]] | Flujos de administrador, verificación, revocación y acceso. |
| [[sintesis/maquinas-de-estado]] | Estados de enrollment, inscripción, certificado y versión. |
| [[sintesis/modelo-de-datos]] | Relaciones, tablas, restricciones y triggers. |
| [[sintesis/configuracion-y-operacion]] | Compose, variables, comandos del Makefile y operación. |
| [[sintesis/seguridad-y-privacidad]] | Medidas por capa y riesgos abiertos. |
| [[sintesis/estado-del-proyecto]] | Cifras, backlog, gaps y trazabilidad. |
| [[sintesis/inconsistencias-detectadas]] | Contradicciones verificadas y decisiones pendientes. |

## Cómo usar esta wiki

- Leer la síntesis primero, luego la fuente o el concepto que responda la pregunta.
- Cada página enlaza a sus relacionadas. Si una página no enlaza a otra, es porque no hay relación directa.
- Cuando la spec o el código cambien, actualizar la página y la entrada de `log.md`.
- Las pruebas `backend/tests/unit/test_llm_wiki.py` y `frontend/tests/unit/wiki/routes.test.ts` fallan si falta cobertura o si un enlace se rompe.
