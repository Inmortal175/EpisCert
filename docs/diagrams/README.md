# Diagramas UML — Sistema de Generación de Certificados

**Fuente de verdad**: los archivos `.puml` (PlantUML) en esta carpeta.
**Artefactos de presentación**: los PDFs renderizados en `pdf/`.
Si `.puml` y PDF divergen, gana el `.puml`.

## Convención de nombres

- `er-*.puml`        → Diagramas Entidad-Relación
- `class-*.puml`     → Diagramas de Clases
- `use-cases.puml`   → Casos de uso
- `states-*.puml`    → Diagramas de Estados
- `activity-*.puml`  → Diagramas de Actividades
- `seq-*.puml`       → Diagramas de Secuencia
- `component.puml`   → Componentes
- `deployment.puml`  → Despliegue

## Índice

### Modelo de datos

| Archivo | Título | Descripción |
|---|---|---|
| [er-v3.puml](er-v3.puml) | E-R v3 | Entidades y relaciones sin redundancias. |
| [class-v3.puml](class-v3.puml) | Clases v3 | Clases, interfaces y servicios del dominio. |

### Comportamiento

| Archivo | Título | Descripción |
|---|---|---|
| [use-cases.puml](use-cases.puml) | Casos de uso | Actores, casos y relaciones include/extend. |
| [states-enrollment.puml](states-enrollment.puml) | Estados — Enrollment | Transiciones de la promoción. |
| [states-person-enrollment.puml](states-person-enrollment.puml) | Estados — PersonEnrollment | Estados de la unidad de trabajo. |
| [states-certificate.puml](states-certificate.puml) | Estados — Certificate | Estado derivado (revocación). |

### Actividades

| Archivo | Título | Descripción |
|---|---|---|
| [activity-excel.puml](activity-excel.puml) | Ingesta de Excel | UC-02. |
| [activity-template.puml](activity-template.puml) | Diseño y publicación | UC-03, UC-04. |
| [activity-issuance.puml](activity-issuance.puml) | Emisión de lote | UC-05. |
| [activity-verification.puml](activity-verification.puml) | Verificación pública | UC-08, UC-09. |

### Secuencia

| Archivo | Título | Descripción |
|---|---|---|
| [seq-excel.puml](seq-excel.puml) | Cargar Excel | UC-02. |
| [seq-publish.puml](seq-publish.puml) | Publicar versión | UC-04. |
| [seq-issuance.puml](seq-issuance.puml) | Emitir lote | UC-05. |
| [seq-verify-dni.puml](seq-verify-dni.puml) | Verificar por DNI | UC-08. |
| [seq-verify-qr.puml](seq-verify-qr.puml) | Verificar por QR | UC-09. |

### Arquitectura

| Archivo | Título | Descripción |
|---|---|---|
| [component.puml](component.puml) | Componentes | Capas, servicios y adaptadores. |
| [deployment.puml](deployment.puml) | Despliegue | Nodos, contenedores y red interna. |

## Cómo renderizar

```
# Requiere plantuml instalado
plantuml -tpdf *.puml -o pdf/
```

O usando el servidor público: http://www.plantuml.com/plantuml

## Referencias

- ADRs: `../adr/`
- Specs: `../spec/`
- Contrato API: `../api/openapi.yaml`
