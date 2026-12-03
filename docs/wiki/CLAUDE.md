# Esquema de la wiki — Sistema de Generación de Certificados

Wiki de segundo cerebro (patrón LLM Wiki) que documenta **toda la aplicación**
para que quien la lea no tenga que abrir el código. Se mantiene junto con la
spec SDD/TDD del proyecto (`AGENTS.md`).

## Dominio
Sistema single-tenant para diseñar plantillas PDF de certificados, cargar
participantes desde Excel, emitir certificados con QR verificable, revocarlos,
enviarlos por email y permitir la verificación pública anónima (por DNI o QR).

## Capas

| Capa | Ubicación | Regla |
|---|---|---|
| Fuentes (`raw`) | El propio repositorio (`spec`, `adr`, `api`, `diagrams`, `traceability`, `backend/`, `frontend/`) | **Inmutables** desde la wiki. Se citan en `source:` del frontmatter; no se copian. |
| Wiki | `docs/wiki/wiki/` | La escribe el agente. El humano lee. |
| Esquema | este archivo | Co-evoluciona con el equipo. |
| Índice | `docs/wiki/index.md` | Se actualiza en cada operación. |
| Registro | `docs/wiki/log.md` | Append-only. |

## Estructura

```
docs/wiki/
|-- CLAUDE.md          esquema (este archivo)
|-- index.md           catálogo de todas las páginas
|-- log.md             registro cronológico
`-- wiki/
    |-- fuentes/       resumen de cada fuente (spec, ADR, OpenAPI, diagramas, trazabilidad)
    |-- conceptos/     ideas y reglas transversales (emisión, snapshot, QR, auth, email…)
    |-- entidades/     modelos ORM (uno por modelo) y actores
    `-- sintesis/      mapas, flujos, referencias y estado del proyecto
```

## Formato de página

Todas las páginas llevan frontmatter YAML obligatorio:

```yaml
---
title: "Título legible"
type: fuente | concepto | entidad | actor | sintesis
tags: [tema-1, tema-2]
source: ["docs/adr/ADR-003-frozen-data-snapshot.md"]
---
```

- Enlaces internos con wikilinks relativos a `wiki/`: `[[conceptos/emision-por-lote]]`.
- Cada página debe enlazarse desde `index.md`. Los huérfanos no se permiten.
- Las referencias a requisitos (`RF-NN`, `RNF-NN`), invariantes (`INV-NN`) y ADR
  (`ADR-NNN`) se escriben completas, con su ID, para que la trazabilidad sea
  buscable.
- Los endpoints se escriben en backticks con la forma exacta de OpenAPI
  (`` `/enrollments/{id}/issue` ``) y las rutas del frontend igual
  (`` `/admin/templates/[id]` ``).
- Los modelos ORM se nombran en backticks con su clase (`` `CertificateType` ``).

## Convenciones de naming
- Archivos en kebab-case, en español sin tildes (`emision-por-lote.md`).
- Entidades: slug del nombre de la clase ORM en kebab-case (`PersonEnrollment` → `person-enrollment.md`).
- Títulos (H1 y `title`) en español con tildes.
- Identificadores técnicos (clases, endpoints, enums, campos) en inglés, como en el código (ADR-001).

## Mantenimiento (reglas del esquema)

1. Leer antes de escribir: nunca sobrescribir una página sin leer su estado.
2. Actualizar `index.md` y añadir una entrada a `log.md` en cada cambio.
3. Si la spec cambia (nuevo RF/RNF/INV, nuevo ADR, nuevo endpoint, nueva ruta o modelo),
   la wiki se actualiza en el mismo ciclo TDD. La prueba `backend/tests/unit/test_llm_wiki.py`
   y `frontend/tests/unit/wiki/routes.test.ts` fallan si falta cobertura.
4. Las contradicciones entre fuentes no se resuelven en silencio: se registran en
   `wiki/sintesis/inconsistencias-detectadas.md`.
5. Lo que no está verificado se marca como tal; no se inventa comportamiento.

## Formato del log

```
## [YYYY-MM-DD] operacion | Detalle
```

Tipos: `init`, `ingest`, `query`, `lint`, `update`.

## Flujo de trabajo de ingesta
Ingesta supervisada: una fuente por ciclo (spec → test rojo → wiki → verde). Las
fuentes cambian poco; la mayoría de las actualizaciones son `update` de páginas
existentes.
