# ADR-001 — Idioma del código y de la UI

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RNF-17, RNF-13
**Controles ISO 27001**: No aplica directamente (localización y mantenibilidad)

---

## Contexto

El sistema tiene dos audiencias distintas que ven "texto":

- **Desarrolladores** que leen y mantienen el código (clases, variables,
  tablas, columnas, tests, mensajes de error de dominio).
- **Usuarios** (Administrador y Verificador anónimo) que ven la UI, los
  mensajes de error y la documentación funcional.

Mezclar idiomas sin una regla produce artefactos inconsistentes: columnas
en español conviviendo con `created_at`, errores de dominio traducidos a
medias, o UI con anglicismos ("Submit", "Enrollment"). Se necesita una
regla única, explícita y verificable.

El sistema es **single-tenant, solo español latinoamericano** (WON'T-08:
no se traduce a otros idiomas en v1), pero el contrato de API y los
esquemas de datos son consumidos por herramientas (OpenAPI, JSON Schema,
`openapi-typescript`) que esperan identificadores estables.

El sistema se despliega para la **UNSCH (Perú)**. El locale es **`es-PE`**
porque difiere de `es-MX` en formatos numéricos (separador decimal `,` y
de miles con espacio fino), léxico y moneda (Soles). Forzar `es-MX`
produciría inconsistencias visibles al usuario final.

## Opciones consideradas

### Opción A — Todo en inglés (código y UI)
- **Pro**: Consistencia total; cero ambigüedad.
- **Contra**: UI y mensajes al usuario en inglés; inaceptable para el
  usuario final (RNF-17 exige español latinoamericano).
- **Veredicto**: ❌ Rechazada.

### Opción B — Todo en español (código y UI)
- **Pro**: Natural para el equipo local.
- **Contra**: Identificadores con acentos/ñ son frágiles; el contrato API
  y las tablas quedarían en español, dificultando librerías y ejemplos;
  los términos técnicos (`snapshot`, `placement`, `token`) no tienen
  traducción precisa y se forzarían traducciones malas.
- **Veredicto**: ❌ Rechazada.

### Opción C — Híbrido: código en inglés, UI/docs en español; términos
técnicos en inglés
- **Pro**: Identificadores estables para el contrato API y las tablas;
  UI en el idioma del usuario; los términos técnicos conservan su forma
  canónica.
- **Contra**: Exige disciplina y revisión para no mezclar.
- **Veredicto**: ✅ Aceptada.

## Decisión

**Se adopta la Opción C.**

- **Código en inglés**: nombres de clases, variables, funciones, tablas,
  columnas, enums, claves de JSON, nombres de tests y códigos de error de
  dominio (`enrollment_not_ready`, `field_definition_wrong_type`).
- **UI, mensajes de usuario y documentación en español latinoamericano**:
  textos de pantalla, títulos de página, mensajes de error mostrados al
  usuario, specs y ADRs.
- **Términos técnicos en inglés**: cuando no exista traducción precisa, se
  mantiene la forma inglesa incluso en la documentación en español
  (`snapshot`, `placement`, `render`, `token`, `payload`).

El **glosario canónico** (`docs/spec/00-glossary.md`) es la fuente de
verdad: cada término tiene su nombre en inglés (el que usa el código) y su
traducción al español para UI/docs, con una sección **"NO es"** para
desambiguar.

**Locale**: `es-PE` (UNSCH, Perú). No `es-MX`, por los formatos numéricos,
léxico y moneda (Soles) descritos en el Contexto.

## Consecuencias

### Positivas
- Contrato de API y esquemas de datos con identificadores estables
  (facilita `openapi-typescript` y la validación con JSON Schema).
- UI y errores de dominio en el idioma del usuario peruano.
- Cero traducciones forzadas de términos técnicos.
- Onboarding: un dev nuevo sabe en qué idioma escribir cada artefacto.
- Cumple RNF-17 (100% de textos de UI en español latinoamericano) y
  aporta a RNF-13 (mantenibilidad).

### Negativas
- Requiere disciplina en code review para no introducir textos de UI en
  inglés ni identificadores en español.
- Los mensajes de error de dominio (código en inglés) deben mapearse a
  texto en español en la capa API/UI; hay que mantener ese mapeo.

### Neutras
- No se prepara i18n multi-idioma (WON'T-08). Si algún día se requiere,
  habrá que extraer los textos a catálogos; la separación actual lo
  facilita.

## Implementación

- `AGENTS.md` fija la regla (sección "Idioma").
- `docs/spec/00-glossary.md` es el vocabulario canónico.
- Fechas en UI con formato `dd/MM/yyyy` o `d 'de' MMMM 'de' yyyy` (RNF-17).
- Reglas de lint (ruff) y de revisión para nombres de Python en inglés.
- Test de verificación (RNF-17): comprobar que los textos de UI provienen de
  un catálogo y no de strings hardcodeados en componentes.

### Backend (Django)
- Los mensajes de error de dominio se traducen con `gettext` /
  `gettext_lazy`. `LANGUAGE_CODE = "es-PE"`.
- El código de error (`code`) va en inglés en el payload RFC 7807;
  el texto mostrado (`detail`) va traducido al español.

### Frontend (Next.js)
- Los textos de UI se gestionan con `next-intl` (o `i18next`). Los
  catálogos viven en `messages/es-PE.json`.
- El frontend puede re-traducir el `code` del backend si quiere su propio
  texto, o mostrar el `detail` tal cual.

### Doble nivel `code` / `detail` (RFC 7807)
El backend emite SIEMPRE dos campos en errores RFC 7807:

- `code`: identificador estable en inglés
  (ej. `"enrollment_not_ready"`). Es lo que el frontend y los tests usan
  para lógica condicional.
- `detail`: texto traducido al español
  (ej. `"El Enrollment debe estar en estado 'ready' para emitir."`).
  Es lo que se muestra al usuario.

El `code` **NUNCA cambia**. El `detail` puede cambiar sin romper clientes.

## Referencias

- `AGENTS.md` — sección "Idioma".
- `docs/spec/00-glossary.md` — vocabulario canónico (inglés/español + "NO es").
- `docs/spec/03-requirements.md` — RNF-17 (idioma de la interfaz), RNF-13.
- `docs/api/openapi.yaml` — propiedades en inglés, `description` en español.
- `docs/diagrams/class-v3.puml` — identificadores de clases y atributos en inglés.
- `docs/diagrams/er-v3.puml` — tablas y columnas en inglés.
- `docs/diagrams/states-enrollment.puml` — títulos y notas en español.
- ADR-009, ADR-010, ADR-011, ADR-013 — documentación en español; código en inglés.
