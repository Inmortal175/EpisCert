---
title: "Requisitos no funcionales (RNF-01 a RNF-47)"
type: fuente
tags: [requisitos, no-funcionales, RNF, seguridad, calidad]
source: ["docs/spec/03-requirements.md"]
---

# Requisitos no funcionales (RNF-01 a RNF-47)

Fuente: `docs/spec/03-requirements.md`, parte C. Clasificados por ISO 25010 en el
resumen de la fuente. Cada RNF tiene métrica, verificación, trazabilidad y prioridad
(MUST, SHOULD o COULD).

## Rendimiento, fiabilidad y funcionalidad

| RNF | Requisito | Explicado en |
|---|---|---|
| RNF-01 | Rendimiento en emisión | [[conceptos/emision-por-lote]] |
| RNF-02 | Rendimiento en verificación | [[conceptos/verificacion-publica]] |
| RNF-03 | Determinismo de render | [[conceptos/renderizado-determinista]] |
| RNF-04 | Disponibilidad | [[sintesis/configuracion-y-operacion]] |
| RNF-15 | Escalabilidad horizontal del worker | [[sintesis/configuracion-y-operacion]] |
| RNF-18 | Tiempo de arranque | [[sintesis/configuracion-y-operacion]] |
| RNF-19 | Respaldo y recuperación | [[sintesis/configuracion-y-operacion]] |

## Seguridad y privacidad

| RNF | Requisito | Explicado en |
|---|---|---|
| RNF-05 | Seguridad de tokens | [[conceptos/token-qr-opaco]] |
| RNF-06 | Privacidad en endpoints públicos | [[conceptos/anti-enumeracion-y-rate-limit]] |
| RNF-07 | Autenticación obligatoria en endpoints admin | [[conceptos/autenticacion-jwt]] |
| RNF-08 | Rate limiting | [[conceptos/anti-enumeracion-y-rate-limit]] |
| RNF-09 | Trazabilidad (auditoría) | [[conceptos/auditoria]] |
| RNF-10 | Integridad de datos | [[fuentes/invariantes]] |
| RNF-20 | Preparación ISO 27001 | [[fuentes/cumplimiento-iso-27001]] |
| RNF-21 | Rotación de refresh tokens | [[conceptos/autenticacion-jwt]] |
| RNF-22 | Detección de reuso de tokens | [[conceptos/autenticacion-jwt]] |
| RNF-23 | Almacenamiento seguro de tokens en cliente | [[conceptos/autenticacion-jwt]] |
| RNF-24 | Respuesta uniforme (anti-enumeración) | [[conceptos/anti-enumeracion-y-rate-limit]] |
| RNF-25 | Auditoría de accesos públicos | [[conceptos/auditoria]] |
| RNF-26 | Alertas de anomalías | [[sintesis/seguridad-y-privacidad]] |
| RNF-27 | TLS obligatorio | [[sintesis/seguridad-y-privacidad]] |
| RNF-28 | Gestión de secretos | [[sintesis/seguridad-y-privacidad]] |
| RNF-29 | Rotación de claves JWT | [[conceptos/autenticacion-jwt]] |
| RNF-30 | Bloqueo por intentos fallidos | [[conceptos/autenticacion-jwt]] |
| RNF-31 | Validación de PDFs subidos | [[sintesis/seguridad-y-privacidad]] |
| RNF-32 | Validación de imágenes subidas | [[sintesis/seguridad-y-privacidad]] |
| RNF-33 | Sanitización de contenido Excel | [[conceptos/carga-de-participantes-excel]] |
| RNF-34 | Prevención de path traversal | [[conceptos/almacenamiento-de-archivos]] |
| RNF-35 | Headers de seguridad HTTP | [[sintesis/seguridad-y-privacidad]] |
| RNF-36 | Cifrado de PDFs sensibles | **gap** declarado en la matriz; ver [[sintesis/estado-del-proyecto]] |
| RNF-37 | Retención de datos | [[sintesis/seguridad-y-privacidad]] |
| RNF-38 | UUID v7 para nuevas entidades | [[conceptos/identificadores-uuid-v7]] |
| RNF-39 | Rate limiting de envíos por email | [[conceptos/envio-de-email]] |
| RNF-40 | Cifrado de credenciales SMTP | [[conceptos/cifrado-de-credenciales]] |
| RNF-41 | Registro de envíos | [[conceptos/envio-de-email]] |

## Usabilidad, compatibilidad, mantenibilidad y portabilidad

| RNF | Requisito | Explicado en |
|---|---|---|
| RNF-11 | Usabilidad del editor | [[sintesis/mapa-frontend]] |
| RNF-12 | Accesibilidad de páginas públicas | [[sintesis/mapa-frontend]] |
| RNF-13 | Mantenibilidad del código (Clean Architecture) | [[conceptos/arquitectura-en-capas]] |
| RNF-14 | Portabilidad de storage | [[conceptos/almacenamiento-de-archivos]] |
| RNF-16 | Compatibilidad de navegadores | [[sintesis/mapa-frontend]] |
| RNF-17 | Idioma de la interfaz (español) | [[conceptos/convenciones-de-idioma]] |
| RNF-42 | Visualización de PDF en modal | [[sintesis/mapa-frontend]] |
| RNF-43 | Cobertura de tests del frontend (umbral 75%) | [[sintesis/estado-del-proyecto]] |
| RNF-44 | Interfaz adaptable a cualquier dispositivo | [[sintesis/mapa-frontend]] |
| RNF-45 | Documentación navegable de la aplicación (esta wiki) | [[sintesis/vision-general]] |
| RNF-46 | El PIN y la clave del firmante nunca salen de la tarjeta ni se registran; la firma solo se acepta con la cadena, vigencia y revocación validadas | [[conceptos/firma-digital-dnie]] |
| RNF-47 | Persistencia compatible con Cloudflare D1: invariantes en la base de datos y sin escrituras a medias | [[conceptos/emision-por-lote]] |

## Notas

- La fuente tiene 30 MUST, 9 SHOULD y 2 COULD (contados al cierre de la fuente;
  RNF-45 se añadió como SHOULD).
- El resumen de la fuente agrupa los RNF por categoría ISO 25010; ese agrupamiento
  está en la sección "Resumen de RNF".

## Relacionado
- [[fuentes/requisitos-funcionales]]
- [[fuentes/matriz-trazabilidad]]
