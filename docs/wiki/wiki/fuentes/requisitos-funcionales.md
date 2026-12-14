---
title: "Requisitos funcionales (RF-01 a RF-26)"
type: fuente
tags: [requisitos, funcionales, RF]
source: ["docs/spec/03-requirements.md"]
---

# Requisitos funcionales (RF-01 a RF-26)

Fuente: `docs/spec/03-requirements.md`, parte B. Cada RF tiene tabla con campos
(prioridad, trazabilidad, verificación). Aquí va la lista con la página de la
wiki donde se explica el comportamiento.

## Administración de certificados

| RF | Requisito | Explicado en |
|---|---|---|
| RF-01 | Gestión de tipos de certificado | [[entidades/certificate-type]] |
| RF-02 | Declaración de campos por tipo | [[entidades/field-definition]] |
| RF-03 | Creación de promociones (`Enrollment`) | [[entidades/enrollment]] |
| RF-04 | Carga de participantes desde Excel | [[conceptos/carga-de-participantes-excel]] |
| RF-05 | Marcado de promoción como lista (`mark-ready`) | [[sintesis/maquinas-de-estado]] |
| RF-06 | Diseño de plantilla (editor) | [[sintesis/mapa-frontend]] |
| RF-07 | Formato de párrafo configurable | [[entidades/paragraph-format]] |
| RF-08 | Publicación inmutable de plantilla | [[conceptos/versionado-de-plantillas]] |
| RF-09 | Emisión de certificados por lote | [[conceptos/emision-por-lote]] |
| RF-10 | Generación de QR por certificado | [[conceptos/token-qr-opaco]] |
| RF-13 | Revocación de certificado | [[conceptos/revocacion]] |
| RF-14 | Auditoría | [[conceptos/auditoria]] |
| RF-16 | Reintento de emisión fallida | [[conceptos/emision-por-lote]] |
| RF-17 | Consulta de auditoría con filtros | [[conceptos/auditoria]] |
| RF-18 | Previsualización de plantilla con datos de prueba | [[entidades/template-version]] |
| RF-22 | Envío de certificados por email | [[conceptos/envio-de-email]] |

## Público y seguridad

| RF | Requisito | Explicado en |
|---|---|---|
| RF-11 | Verificación pública por DNI | [[conceptos/verificacion-publica]] |
| RF-12 | Verificación pública por QR | [[conceptos/verificacion-publica]] |
| RF-15 | Descarga de certificado (admin y público) | [[conceptos/verificacion-publica]] |
| RF-19 | Autenticación de administrador | [[conceptos/autenticacion-jwt]] |
| RF-20 | Protección de endpoints públicos (rate limit) | [[conceptos/anti-enumeracion-y-rate-limit]] |
| RF-21 | Anti-enumeración | [[conceptos/anti-enumeracion-y-rate-limit]] |
| RF-23 | Home pública con buscador | [[sintesis/mapa-frontend]] |
| RF-25 | Identidad institucional configurable (nombre, autor del PDF, correo) | [[entidades/institution-settings]] |
| RF-26 | Orden de emisión firmada con DNI electrónico (1 a 4 firmas) que habilita la emisión automática; el sello visual queda como respaldo | [[conceptos/firma-digital-dnie]] |

## Notas

- La fuente lista RF-01 a RF-23. **RF-24** se cita en ADR-024 y en el backlog
  (branding), pero no está declarado aquí. Ver [[sintesis/inconsistencias-detectadas]].
- La matriz de trazabilidad asigna a cada RF una lista de pruebas:
  [[fuentes/matriz-trazabilidad]].

## Relacionado
- [[fuentes/requisitos-no-funcionales]]
- [[fuentes/casos-de-uso]]
