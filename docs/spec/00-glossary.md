# Glosario Canónico — Sistema de Generación de Certificados

**Regla de idioma**: los términos canónicos están en inglés (nombre que usa el código).
La traducción al español es para documentación y UI. Cuando un término técnico no
tiene traducción precisa (ej. *snapshot*, *placement*), se mantiene en inglés incluso
en la documentación en español.

**Regla de desambiguación**: cada entrada tiene una sección **NO es** para evitar
confusiones entre términos que en español coloquial se solapan.

---

## Person
**Español**: Persona
**Definición**: Identidad única de una persona física, identificada por su DNI.
Contiene solo datos de identidad (dni, full_name, email).
**NO es**: el participante de un curso (eso es PersonEnrollment).
**NO es**: el titular de un certificado (esa relación se deriva vía PersonEnrollment → Certificate).
**Invariante**: `dni` es único en todo el sistema (INV-05).
**Ciclo de vida**: se crea en la primera carga de Excel que lo menciona; nunca se elimina.

---

## CertificateType
**Español**: Tipo de Certificado
**Definición**: Categoría lógica de certificado (ej. "Curso Python 2025 – Básico").
Define qué campos (`FieldDefinition`) requiere y qué plantillas puede usar.
**NO es**: una emisión concreta (eso es Certificate).
**NO es**: una promoción (eso es Enrollment).
**Ciclo de vida**: creado por el administrador; puede desactivarse (`active=false`) pero no eliminarse si tiene emisiones.

---

## FieldDefinition
**Español**: Definición de Campo
**Definición**: Declaración de un campo que aparece en un CertificateType.
Tiene `key` (nombre lógico), `source` (de dónde viene el valor), `data_type` y `required`.
**NO es**: la posición donde se dibuja (eso es FieldPlacement).
**NO es**: el valor concreto de un certificado (eso está en `data_snapshot`).
**Invariante**: `(certificate_type_id, key)` es único.
**Ejemplos de `source`**:
- `person`: viene de la tabla Person (`dni`, `full_name`, `email`).
- `enrollment`: viene de `PersonEnrollment.row_data` (columnas del Excel).
- `system`: lo genera el sistema (`issue_date`, `certificate_code`).
- `literal`: texto fijo declarado en el FieldDefinition.

---

## Template
**Español**: Plantilla
**Definición**: Agrupador lógico de versiones de una misma plantilla de certificado.
**NO es**: un PDF concreto (eso es TemplateVersion).
**Ciclo de vida**: se crea una vez por CertificateType (o varias si hay diseños alternativos); nunca se elimina.

---

## TemplateVersion
**Español**: Versión de Plantilla
**Definición**: Un PDF concreto con su conjunto de `FieldPlacement` e `ImagePlacement`.
Es la unidad inmutable de diseño.
**NO es**: la plantilla lógica (eso es Template).
**Invariante**: una vez `published_at IS NOT NULL`, no se pueden modificar sus placements (INV-01).
**Ciclo de vida**: `draft` (editable) → `published` (inmutable). Para cambios, se clona y se crea nueva versión.

---

## FieldPlacement
**Español**: Colocación de Campo
**Definición**: Posición y dimensiones de un `FieldDefinition` sobre una `TemplateVersion`.
Coordenadas relativas (0–1) sobre el lienzo de la página.
**NO es**: el formato del texto (eso es ParagraphFormat, 1:1).
**Invariante**: `x_ratio + w_ratio <= 1`, `y_ratio + h_ratio <= 1` (INV-03).

---

## ParagraphFormat
**Español**: Formato de Párrafo
**Definición**: Configuración de presentación del texto de un `FieldPlacement`:
alineación, valign, fuente, tamaño, color, line-height, overflow, uppercase, prefix/suffix, date_format.
**NO es**: la posición (eso está en FieldPlacement).
**Analogía**: es el "formato de párrafo" de Word, pero aplicado a un campo posicionado.

---

## ImagePlacement
**Español**: Colocación de Imagen
**Definición**: Posición y dimensiones de un `Asset` (firma, sello, logo) sobre una `TemplateVersion`.
**NO es**: la imagen en sí (eso es Asset).
**Regla**: si la plantilla es `pdf_presigned=true`, los placements con `only_if_presigned_false=true` no se aplican.

---

## Asset
**Español**: Recurso
**Definición**: Archivo de imagen (firma, sello, logo) con su hash SHA-256.
**NO es**: el PDF de la plantilla (eso es TemplateVersion.pdf_uri).

---

## EnrollmentBatch
**Español**: Lote de Carga
**Definición**: Una carga concreta de Excel, con su hash, contadores y trazabilidad.
**NO es**: una promoción (eso es Enrollment).
**NO es**: una fila del Excel (eso es PersonEnrollment).
**Uso**: permite idempotencia por hash de archivo y trazabilidad de cada carga.

---

## Enrollment
**Español**: Promoción
**Definición**: Agrupador que asocia un CertificateType con un conjunto de personas que lo recibirán en una fecha determinada (ej. "Promoción 2025-1").
**NO es**: la inscripción individual de una persona (eso es PersonEnrollment).
**NO es**: un lote de Excel (eso es EnrollmentBatch).
**Estados**: `draft → ready → issuing → issued → archived`.
**Ciclo de vida**: puede tener múltiples `EnrollmentBatch` (varias cargas de Excel).

---

## PersonEnrollment
**Español**: Inscripción de Persona
**Definición**: La relación entre una Person y un Enrollment, con los datos crudos del Excel (`row_data`) y el estado del proceso de emisión.
**NO es**: un certificado (eso es Certificate; la relación es 1:1 opcional).
**Estados**: `pending → issued` / `pending → error` / `pending → skipped`.
**Invariante**: `(enrollment_id, person_id)` es único (INV-04).
**Excepción**: la unicidad es parcial: aplica a filas no-skipped
(`WHERE status != 'skipped'`). Un duplicado dentro del mismo Excel se
registra como `skipped` conservando la persona (ADR-015).
**person NULL**: si la fila del Excel no pudo resolverse (DNI ausente/inválido
o fila vacía), `person` queda `NULL`; el `PersonEnrollment` se conserva para
trazabilidad de cada fila (US-01, ADR-014).
**Es**: la unidad de trabajo del proceso de emisión.

---

## Certificate
**Español**: Certificado
**Definición**: El PDF emitido con el `data_snapshot` congelado y el `pdf_sha256` verificable.
**NO es**: la plantilla (eso es TemplateVersion).
**NO es**: un PersonEnrollment (la relación es 1:1, pero son cosas distintas).
**Estado**: derivado (`issued` si no hay CertificateRevocation; `revoked` si la hay). **No** se almacena como columna.
**Invariante**: se crea solo desde un PersonEnrollment `pending`, y es idempotente por PersonEnrollment (INV-06).

---

## VerificationToken
**Español**: Token de Verificación
**Definición**: Token opaco asociado 1:1 a un Certificate, que se codifica en el QR.
**NO es**: el DNI ni un dato identificable. No contiene información del titular.
**Invariante**: ≥32 bytes de entropía, único, opaco (INV-07).
**Ciclo de vida**: creado al emitir; nunca se reutiliza. Puede expirar.

---

## CertificateRevocation
**Español**: Revocación de Certificado
**Definición**: Registro de revocación de un Certificate, con motivo, fecha y actor.
**NO es**: un cambio de estado del Certificate. La existencia de esta fila *define* el estado `revoked`.
**Invariante**: 1:1 opcional con Certificate. No se puede revocar dos veces.

---

## AuditLog
**Español**: Auditoría
**Definición**: Registro inmutable de acciones relevantes (emisión, verificación, revocación, publicación de plantilla, carga de Excel).
**NO es**: log de aplicación (eso es infraestructura, no dominio).
**Uso**: trazabilidad legal, debugging de flujos, análisis de uso.

---

## Snapshot
**Español**: Instantánea
**Definición**: Copia congelada de los datos usados para emitir un certificado, guardada en `Certificate.data_snapshot`.
**NO es**: un backup de la base de datos.
**Uso**: garantiza que el certificado se puede re-renderizar idéntico años después, aunque cambien los datos de origen.
**Invariante**: autodescriptivo: incluye `template_version_id`, `field_keys` usados, y `system_fields` (INV-08).

---

## Placement
**Español**: Colocación
**Definición**: Término genérico para `FieldPlacement` o `ImagePlacement`. Ambos posicionan algo sobre una `TemplateVersion` con coordenadas relativas.
**NO es**: una entidad del modelo. Es un concepto transversal.

---

## Renderizado determinista
**Definición**: Propiedad por la cual la misma `(TemplateVersion, data_snapshot)` produce byte-a-byte el mismo PDF, mismo `pdf_sha256`.
**Uso**: es lo que permite verificar que un certificado no fue alterado.
**Implicaciones**:
- Fuentes embebidas con subset fijo.
- Sin fechas de creación en metadatos del PDF.
- Orden de capas determinista.
- Sin aleatoriedad en el orden de campos.

---

## Estado almacenado vs. estado derivado
**Estado almacenado**: existe una columna `status` en la tabla (Enrollment, PersonEnrollment).
**Estado derivado**: se calcula a partir de otras filas (Certificate → de CertificateRevocation).
**Regla del proyecto**: si un estado es derivable, NO se almacena. Se evita la redundancia.
---

## Orden de emisión
**Definición**: PDF de una hoja que resume una promoción lista para emitir (tipo de certificado, versión de plantilla, cantidad de participantes y `data_root`). Lo firman de 1 a 4 personas con su DNIe; con todas las firmas queda autorizada y habilita la emisión automática (RF-26).
**Regla**: su estado se deriva de sus firmas y de la marca de anulada; no se almacena.

## Data root
**Definición**: Raíz de un árbol de Merkle SHA-256 sobre los datos estables de cada participante, con una sal privada por orden. Cada certificado guarda una prueba de que su hoja pertenece a esa raíz.
