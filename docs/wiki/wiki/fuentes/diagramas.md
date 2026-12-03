---
title: "Diagramas PlantUML"
type: fuente
tags: [diagramas, plantuml, secuencia, estados, componentes]
source: ["docs/diagrams/"]
---

# Diagramas PlantUML

Fuente: `docs/diagrams/`. 17 archivos `.puml` con su versión PDF en `docs/diagrams/pdf/`.
Verificados con `plantuml -checkonly` (17/17, iteración A).

| Diagrama | Tipo | Qué muestra | Explicado en |
|---|---|---|---|
| `use-cases.puml` | Casos de uso | Actores y casos de uso. | [[fuentes/casos-de-uso]] |
| `activity-excel.puml` | Actividad | Carga de participantes desde Excel. | [[conceptos/carga-de-participantes-excel]] |
| `activity-template.puml` | Actividad | Diseño, versionado y publicación de plantilla. | [[conceptos/versionado-de-plantillas]] |
| `activity-issuance.puml` | Actividad | Emisión por lote. | [[conceptos/emision-por-lote]] |
| `activity-verification.puml` | Actividad | Verificación pública. | [[conceptos/verificacion-publica]] |
| `seq-excel.puml` | Secuencia | Ingesta Excel entre capas. | [[conceptos/carga-de-participantes-excel]] |
| `seq-issuance.puml` | Secuencia | Emisión entre servicios. | [[conceptos/emision-por-lote]] |
| `seq-publish.puml` | Secuencia | Publicación de versión. | [[conceptos/versionado-de-plantillas]] |
| `seq-verify-dni.puml` | Secuencia | Verificación por DNI. | [[conceptos/verificacion-publica]] |
| `seq-verify-qr.puml` | Secuencia | Verificación por QR. | [[conceptos/verificacion-publica]] |
| `states-enrollment.puml` | Estados | `Enrollment`. | [[sintesis/maquinas-de-estado]] |
| `states-person-enrollment.puml` | Estados | `PersonEnrollment`. | [[sintesis/maquinas-de-estado]] |
| `states-certificate.puml` | Estados | `Certificate` (issued/revoked). | [[sintesis/maquinas-de-estado]] |
| `class-v3.puml` | Clases | Modelo de dominio v3. | [[sintesis/modelo-de-datos]] |
| `er-v3.puml` | Entidad-relación | Esquema de base de datos v3. | [[sintesis/modelo-de-datos]] |
| `component.puml` | Componentes | Piezas del sistema. | [[sintesis/mapa-backend]] |
| `deployment.puml` | Despliegue | Contenedores de Docker Compose. | [[sintesis/configuracion-y-operacion]] |

## Nota
La asociación diagrama → página se hace por nombre de archivo y tema; no se revisó el contenido de cada `.puml`. Los diagramas son documentación de diseño. Si el código cambia y el diagrama no,
la fuente manda: la wiki describe el comportamiento verificado y señala el diagrama
como referencia visual.
