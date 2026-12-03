---
title: "Visión general de la aplicación"
type: sintesis
tags: [vision, resumen, punto-de-entrada, dominio]
source: ["README.md", "docs/spec/02-use-cases.md", "docs/spec/03-requirements.md", "AGENTS.md"]
---

# Visión general de la aplicación

**Sistema de Generación de Certificados.** Permite diseñar plantillas de certificado en
PDF, cargar a los participantes desde Excel, emitir certificados con un código QR
verificable, revocarlos, enviarlos por correo y dejar que cualquier persona compruebe
su validez en línea. Es **single-tenant**: un solo rol (Administrador) y un
verificador público anónimo.

## Qué hace, en una frase por área

| Área | Qué resuelve | Entrada |
|---|---|---|
| Tipos de certificado | Qué campos tiene cada certificado y de dónde sale cada dato. | `/admin/certificate-types` |
| Plantillas | Diseñar el PDF con campos y firmas, versionarlo y publicarlo de forma inmutable. | `/admin/templates` |
| Promociones | Agrupar a los participantes de una fecha y cargar su Excel. | `/admin/enrollments` |
| Emisión | Generar un PDF por participante con snapshot, QR y hash. | `/admin/enrollments/[id]/issue` |
| Verificación | Comprobar un certificado por DNI, QR o token, sin iniciar sesión. | `/` y `/verify/[token]` |
| Revocación | Invalidar un certificado sin borrarlo. | `/admin/certificates/[id]` |
| Correo | Enviar el enlace de verificación a cada participante. | `/admin/settings/email` |
| Auditoría | Registro de acciones para trazabilidad. | `/admin/audit` |
| Branding | Color y logo configurables. | `/admin/settings/branding` |

## Ruta típica de un administrador

1. Crear el **tipo de certificado** y declarar sus campos.
2. Diseñar la **plantilla** en el editor, guardar y **publicar** la versión.
3. Crear una **promoción** y **cargar el Excel** de participantes.
4. Marcarla como **lista** y **emitir**.
5. **Enviar** los certificados por email.
Detalle en [[sintesis/flujos-end-to-end]].

## Cómo está construida

- Backend: Django 5 + DRF + PostgreSQL 15 + Redis 7, en Clean Architecture ([[sintesis/mapa-backend]]).
- Frontend: Next.js 15 (App Router) + TypeScript + Tailwind + react-konva para el editor ([[sintesis/mapa-frontend]]).
- Todo corre en Docker Compose ([[sintesis/configuracion-y-operacion]]).
- Metodología SDD + TDD con trazabilidad completa ([[conceptos/sdd-tdd-y-trazabilidad]]).

## Ideas que sostienen el diseño

1. **Lo emitido no cambia.** Snapshot congelado, plantilla publicada inmutable y render determinista ([[conceptos/snapshot-congelado]], [[conceptos/renderizado-determinista]]).
2. **Lo público no revela personas.** Token opaco, lista blanca de campos y anti-enumeración ([[conceptos/token-qr-opaco]], [[conceptos/anti-enumeracion-y-rate-limit]]).
3. **Lo derivable no se guarda.** El estado `revoked` sale de la revocación ([[conceptos/revocacion]]).

## Dónde empezar según la pregunta

| Pregunta | Página |
|---|---|
| ¿Qué es cada término? | [[fuentes/glosario-canonico]] |
| ¿Qué reglas nunca pueden romperse? | [[fuentes/invariantes]] |
| ¿Qué debe hacer el sistema? | [[fuentes/requisitos-funcionales]], [[fuentes/requisitos-no-funcionales]] |
| ¿Cómo se usa cada pantalla? | [[sintesis/mapa-frontend]] |
| ¿Qué endpoint llamo? | [[sintesis/referencia-api]] |
| ¿Cómo se relacionan los datos? | [[sintesis/modelo-de-datos]] |
| ¿En qué estado está el proyecto? | [[sintesis/estado-del-proyecto]] |
| ¿Qué está mal o es contradictorio? | [[sintesis/inconsistencias-detectadas]] |
