# Casos de Uso — Sistema de Generación de Certificados

**Convenciones**:
- Cada US tiene ID estable (`US-NN`) que no se reutiliza.
- Los términos técnicos siguen el glosario (`00-glossary.md`).
- Los invariantes referenciados (`INV-NN`) están en `01-invariants.md`.
- Cada US se traza a un UC del diagrama de casos de uso y genera un conjunto de tests.

**Actores**:
- **Administrador** — único rol autenticado (single-tenant).
- **Verificador anónimo** — sin login, endpoints públicos.

---

## US-01 — Cargar Excel de participantes

**Actor**: Administrador
**UC**: UC-02
**Invariantes**: INV-04, INV-05
**Diagramas**: Actividad "Ingesta de Excel", Secuencia "Cargar Excel"

### Precondición
- Existe un `CertificateType` con sus `FieldDefinition` declarados.
- Existe un `Enrollment` en estado `draft` asociado a ese CertificateType.
- El archivo Excel tiene columnas que se pueden mapear a los `FieldDefinition`.

### Flujo principal
1. El Administrador selecciona el `Enrollment` destino.
2. Sube un archivo `.xlsx`.
3. El sistema calcula el SHA-256 del archivo.
4. El sistema verifica que no exista un `EnrollmentBatch` previo con el mismo hash.
5. El sistema solicita al Administrador mapear columnas del Excel a los `FieldDefinition`.
6. El Administrador confirma el mapeo.
7. El sistema crea un `EnrollmentBatch` con `total_rows` = filas del Excel.
8. Para cada fila:
   1. Si la fila está vacía → se marca como `skipped` con motivo "fila vacía".
   2. Si el DNI está ausente o inválido → se crea `PersonEnrollment` con `status=error`.
   3. Si el DNI es válido → se resuelve la `Person` por DNI (upsert, INV-05).
   4. Se validan los campos `required` contra `row_data`.
   5. Si faltan campos → `PersonEnrollment` con `status=error`.
   6. Si todo OK → se crea `PersonEnrollment` con `status=pending` (INV-04).
9. El sistema actualiza los contadores del `EnrollmentBatch` (`ok_rows`, `error_rows`).
10. El sistema registra un `AuditLog`.
11. El sistema devuelve el reporte: `{ batch_id, ok_rows, error_rows, errors_csv_url }`.

### Flujos alternos

**A1 — Archivo ya procesado (idempotencia por SHA-256)**
- En el paso 4, si ya existe un `EnrollmentBatch` con el mismo `file_sha256`:
  - El sistema devuelve el reporte del batch existente.
  - No se reprocesa el archivo.
  - No se crea ningún `PersonEnrollment`.

**A2 — Fila con DNI duplicado dentro del mismo Excel**
- En el paso 8, si el `(enrollment_id, person_id)` ya existe (INV-04):
  - La fila se marca como `skipped` con motivo "inscripción duplicada".
  - `ok_rows` no se incrementa.

**A3 — Person existente con datos distintos en el Excel**
- En el paso 8.3, si la `Person` existe pero los datos del Excel difieren:
  - Se reutiliza la `Person` existente (no se actualiza).
  - Los datos del Excel se guardan en `PersonEnrollment.row_data`.
  - Se registra en `AuditLog` que hubo discrepancia.

**A4 — Error al persistir un `PersonEnrollment`**
- En el paso 8.6, si falla la inserción:
  - Se captura la excepción.
  - El `PersonEnrollment` se marca como `error` con el mensaje.
  - El proceso continúa con la siguiente fila (no aborta el lote).

### Postcondición
- Existe un `EnrollmentBatch` con contadores correctos.
- Existen `PersonEnrollment` en estado `pending`, `error` o `skipped`.
- Existen `Person` nuevas o reutilizadas.
- El reporte es descargable y auditable.

### Criterios de aceptación

```gherkin
# language: es
Característica: Carga de Excel de participantes

  Antecedentes:
    Dado un CertificateType "Curso Python 2025"
    Y un FieldDefinition "nombre" source=person required=true
    Y un FieldDefinition "dni" source=person required=true
    Y un FieldDefinition "nota" source=enrollment required=true
    Y un Enrollment "Promoción 2025-1" en estado draft

  Escenario: Carga exitosa de un Excel con 3 filas válidas
    Cuando el administrador sube un Excel con 3 filas y DNI únicos
    Y confirma el mapeo columnas → FieldDefinition
    Entonces se crea un EnrollmentBatch con total_rows=3, ok_rows=3, error_rows=0
    Y se crean 3 Person (una por DNI)
    Y se crean 3 PersonEnrollment con status=pending
    Y se registra un AuditLog con action="excel_ingested"

  Escenario: Reutilizar Person existente
    Dado una Person con dni="12345678" y full_name="Juan Pérez"
    Cuando el administrador sube un Excel con una fila dni="12345678"
    Entonces no se crea una nueva Person con ese DNI
    Y la PersonEnrollment apunta a la Person existente
    Y la Person conserva full_name="Juan Pérez" aunque el Excel diga otro nombre

  Escenario: Fila con DNI inválido
    Cuando el administrador sube un Excel con una fila sin DNI
    Entonces se crea un PersonEnrollment con status=error
    Y error_message contiene "dni_ausente"
    Y ok_rows no se incrementa para esa fila

  Escenario: Fila con campos required faltantes
    Cuando el administrador sube un Excel con una fila sin "nota"
    Entonces se crea un PersonEnrollment con status=error
    Y error_message contiene "required_field_missing:nota"

  Escenario: Fila vacía
    Cuando el administrador sube un Excel con una fila completamente vacía
    Entonces se crea un PersonEnrollment con status=skipped
    Y error_message contiene "empty_row"

  Escenario: Cargar el mismo archivo dos veces no duplica
    Dado un Excel ya procesado exitosamente (100 filas, 100 PersonEnrollment)
    Cuando el administrador sube el mismo archivo otra vez
    Entonces el sistema detecta el mismo file_sha256
    Y no se crea ningún EnrollmentBatch nuevo
    Y no se crea ningún PersonEnrollment nuevo
    Y la respuesta es el reporte del batch anterior

  Escenario: Duplicado dentro del mismo Excel
    Cuando el administrador sube un Excel con dos filas con el mismo DNI
    Entonces se crea 1 Person
    Y se crea 1 PersonEnrollment con status=pending
    Y se crea 1 PersonEnrollment con status=skipped y motivo "duplicate_in_excel"

  Escenario: Descargar la plantilla de carga
    Dado un Enrollment cuyo CertificateType define los campos DNI, Nombre y Nota
    Cuando el administrador descarga la plantilla XLSX
    Entonces recibe un archivo .xlsx con una columna por campo (encabezados = label)
    Y la plantilla no contiene filas de datos (solo el encabezado)

  Escenario: Descargar plantilla sin campos definidos
    Dado un Enrollment cuyo CertificateType no tiene FieldDefinition
    Cuando el administrador intenta descargar la plantilla XLSX
    Entonces la API responde 409 con código "certificate_type_has_no_fields"
    Y la UI muestra una guía para definir los campos primero

  Escenario: Agregar un participante de forma unitaria
    Dado un Enrollment en estado draft
    Cuando el administrador envía dni, nombre y los campos obligatorios
    Entonces se crea (o reutiliza) la Person por DNI (INV-05)
    Y se crea un PersonEnrollment en estado pending
    Y se registra el evento de auditoría "participant_added"

  Escenario: Agregar un asistente desde la promoción en un modal
    Dado el detalle de una Enrollment en estado draft
    Cuando el administrador pulsa "Agregar asistente"
    Entonces se abre un modal con el formulario de campos del tipo de certificado
    Y al enviarlo se crea el PersonEnrollment sin salir del detalle
    Y la lista de inscripciones se refresca
  Escenario: Descargar la plantilla desde la promoción
    Dado el detalle de una Enrollment
    Cuando el administrador pulsa "Descargar plantilla"
    Entonces descarga el XLSX de formato de carga (una columna por campo)
  Escenario: Tipo de certificado sin campos definidos
    Dado una Enrollment cuyo CertificateType no tiene FieldDefinition
    Cuando el administrador abre el modal "Agregar asistente"
    Entonces el modal muestra un aviso con enlace a "Tipos de certificado"
    Y no ofrece el botón de guardar (no hay campos que completar)

  Escenario: Rechazar un participante duplicado
    Dado un participante ya inscrito en la promoción
    Cuando el administrador intenta agregarlo de nuevo
    Entonces la API responde 409 con código "duplicate_participant"

  Escenario: Rechazar un participante con DNI inválido
    Cuando el administrador envía un DNI con formato inválido
    Entonces la API responde 400 con código "invalid_dni"

  Escenario: Descargar el CSV de errores de una carga
    Dado un EnrollmentBatch con filas en estado error o skipped
    Cuando el administrador descarga el CSV de errores
    Entonces recibe un text/csv con las filas fallidas y su motivo
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-02 |
| INV | INV-04, INV-05 |
| Diagramas | Actividad ExcelIngestion, Secuencia Seq_ExcelIngestion |
| Tests unitarios | `test_person_resolver_*`, `test_excel_row_validation_*`, `ParticipantForm.test.tsx` |
| Tests integración | `test_excel_ingestion_*` |
| Tests API | `test_post_enrollment_upload_*`, `test_participants.py`, `test_ingestion_errors_csv.py` |

---

## US-02 — Diseñar/versionar plantilla

**Actor**: Administrador
**UC**: UC-03
**Invariantes**: INV-03, INV-09
**Diagramas**: Actividad "Diseño y publicación", Secuencia "Publicar TemplateVersion"

### Precondición
- Existe un `CertificateType` con al menos un `FieldDefinition`.
- Existe un `Template` o se va a crear.

### Flujo principal
1. El Administrador selecciona el `CertificateType`.
2. El sistema crea un `Template` si no existe, o selecciona el existente.
3. El sistema crea una `TemplateVersion` en estado `draft`:
   - Si existe versión publicada → clona la última y le asigna `version + 1`.
   - Si no existe → crea v1 desde cero.
4. El Administrador sube el PDF de la plantilla.
5. El sistema:
   - Calcula `pdf_sha256`.
   - Extrae `page_count`, `width_pt`, `height_pt`.
   - Almacena el PDF vía `StorageAdapter`.
6. El Administrador marca `pdf_presigned` (true/false).
7. Si `pdf_presigned=false`, sube imágenes de firma/sello como `Asset`.
8. El Administrador coloca `FieldPlacement` en el canvas:
   - Selecciona un `FieldDefinition`.
   - Define posición (x_ratio, y_ratio, w_ratio, h_ratio).
   - Define `ParagraphFormat` (align, valign, font, overflow, etc.).
   - Herramientas de edición disponibles (R3), **solo en versiones `draft`** (una versión publicada es de solo lectura):
     - **Snap a grid** (toggle; paso configurable 1% / 2% / 5%; default 1%).
     - **Alineación** a la página: izquierda, centro-H, derecha, arriba, medio-V, abajo.
     - **Duplicar** (`Ctrl+D`) con offset `+0.02` en x e y.
     - **Capas**: traer al frente (`z_index = max + 1`) / enviar al fondo (`z_index = min - 1`).
     - **Undo/Redo** (`Ctrl+Z` / `Ctrl+Shift+Z`): pila en memoria; se reinicia al guardar o recargar.
     - **Eliminar** (`Delete`/`Backspace` o botón).
9. Si `pdf_presigned=false`, el Administrador coloca `ImagePlacement` para firma/sello.
10. El sistema valida cada placement:
    - INV-03: ratios en [0,1], no exceden canvas.
    - INV-09: coherencia de `certificate_type_id`.
11. El Administrador previsualiza con datos de prueba.
12. El sistema persiste los placements.

### Flujos alternos

**A1 — Placements fuera de bounds**
- En el paso 10, si `x_ratio + w_ratio > 1` o `y_ratio + h_ratio > 1`:
  - El sistema rechaza el placement con `ValidationError(code="placement_exceeds_canvas")`.

**A2 — FieldDefinition de otro CertificateType**
- En el paso 10, si `field_definition.certificate_type_id != template.certificate_type_id`:
  - El sistema rechaza el placement con `ValidationError(code="field_definition_wrong_type")`.

**A3 — Clonar versión publicada**
- En el paso 3, si hay versión publicada:
  - Se clona con `published_at=NULL`.
  - Los `FieldPlacement` e `ImagePlacement` se duplican.
  - Modificar la nueva versión no afecta a la publicada.

**A4 — Cancelar antes de publicar**
- El Administrador puede descartar una `TemplateVersion` en draft.
- Se eliminan sus placements y el PDF temporal.

### Postcondición
- Existe una `TemplateVersion` en `draft` con placements válidos.
- Puede previsualizarse con datos de prueba.
- Aún no es apta para emitir hasta publicarse (US-04).

### Criterios de aceptación

```gherkin
# language: es
Característica: Diseño de plantilla

  Antecedentes:
    Dado un CertificateType "Curso Python 2025"
    Y un FieldDefinition "nombre" con certificate_type="Curso Python 2025"

  Escenario: Crear primera versión de plantilla
    Cuando el administrador crea una plantilla para "Curso Python 2025"
    Entonces se crea un Template asociado al CertificateType
    Y se crea una TemplateVersion v1 con published_at nulo

  Escenario: Clonar versión publicada
    Dado una TemplateVersion v1 publicada con 3 FieldPlacement
    Cuando el administrador crea una nueva versión
    Entonces se crea v2 con published_at nulo
    Y v2 tiene los mismos 3 FieldPlacement que v1
    Y modificar v2 no cambia v1

  Escenario: Placement fuera del canvas es rechazado
    Dado un FieldPlacement con x_ratio=0.80, w_ratio=0.30
    Cuando el sistema valida el placement
    Entonces se lanza ValidationError con código "placement_exceeds_canvas"
    Y no se persiste

  Escenario: FieldDefinition de otro tipo es rechazado
    Dado un FieldDefinition del CertificateType "Curso Java"
    Cuando el sistema intenta colocarlo en la plantilla de "Curso Python 2025"
    Entonces se lanza ValidationError con código "field_definition_wrong_type"

  Escenario: Plantilla no pre-firmada requiere firma como Asset
    Cuando el administrador marca pdf_presigned=false
    Y no sube ninguna imagen de firma
    Entonces el sistema permite guardar el draft
    Pero al publicar exige al menos un ImagePlacement de tipo "signature"

  Escenario: Snap a grid
    Dado un FieldPlacement seleccionado con snap a grid activo (paso 1%)
    Cuando el administrador lo arrastra a x_ratio=0.123
    Entonces la posición resultante se ajusta al múltiplo de 0.01 más cercano
    Y el placement se marca como modificado (dirty)

  Escenario: Alineación a la página
    Dado un FieldPlacement seleccionado
    Cuando el administrador elige "centrar horizontalmente"
    Entonces x_ratio = (1 - w_ratio) / 2
    Y el placement se marca como modificado

  Escenario: Duplicar placement
    Dado un FieldPlacement en x_ratio=0.10, y_ratio=0.40
    Cuando el administrador pulsa Ctrl+D
    Entonces se crea un nuevo placement con x_ratio=0.12, y_ratio=0.42
    Y ambos coexisten en el editor

  Escenario: Agregar el QR al diseño
    Dado el editor de una TemplateVersion
    Cuando el administrador pulsa "Agregar QR"
    Entonces el sistema crea (o reutiliza) el Asset QR singleton vía POST /assets/qr
    Y agrega un ImagePlacement de ese asset al lienzo
    Y el QR se visualiza en el lienzo
    Y la emisión ya no falla por "no_qr_placement"

  Escenario: Agregar QR dos veces no duplica
    Dado el editor con un ImagePlacement del Asset QR singleton ya colocado
    Cuando el administrador pulsa "Agregar QR" nuevamente
    Entonces el sistema no agrega otro ImagePlacement
    Y selecciona el placement QR existente

  Escenario: Formato de párrafo previsualizado en vivo
    Dado un FieldPlacement "nombre" seleccionado con ParagraphFormat por defecto
    Cuando el administrador cambia color, tamaño de letra o alineación
    Entonces el texto "nombre" del lienzo se redibuja de inmediato con esos valores
    Y no requiere guardar para verse

  Escenario: Re-alta de un campo eliminado
    Dado un FieldPlacement "nombre" guardado en la versión
    Cuando el administrador lo elimina y guarda
    Entonces "nombre" vuelve a listarse como disponible en la paleta de campos
    Y puede volver a colocarse (INV-09: a lo sumo un placement por campo)

  Escenario: Undo/Redo de una edición
    Dado un FieldPlacement movido por el administrador
    Cuando el administrador pulsa Ctrl+Z
    Entonces la posición vuelve al valor anterior
    Y al pulsar Ctrl+Shift+Z se reaplica el movimiento
    Y la pila de undo se reinicia al guardar
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-03 |
| INV | INV-03, INV-09 |
| Diagramas | Actividad TemplatePublish, Secuencia Seq_TemplatePublish |
| Tests unitarios | `test_placement_validator_*`, `test_paragraph_format_*` |
| Tests integración | `test_template_version_clone_*`, `test_field_placement_bounds_*` |
| Tests API | `test_post_template_version_*` |

---

## US-03 — Publicar versión de plantilla

**Actor**: Administrador
**UC**: UC-04
**Invariantes**: INV-01
**Diagramas**: Actividad "Diseño y publicación", Secuencia "Publicar TemplateVersion"

### Precondición
- Existe una `TemplateVersion` en estado `draft`.
- Tiene al menos un `FieldPlacement`.
- Todos los placements pasan las validaciones (INV-03, INV-09).

### Flujo principal
1. El Administrador confirma la publicación.
2. El sistema bloquea la fila con `SELECT ... FOR UPDATE`.
3. El sistema valida que `published_at IS NULL`.
4. El sistema valida que haya al menos un `FieldPlacement`.
5. El sistema re-valida todos los invariantes.
6. El sistema actualiza `published_at = now()` y marca esta versión como la
   **vigente** del tipo de certificado (activa `CertificateType.active_version`).
7. Un trigger PostgreSQL impide futuras modificaciones a placements (INV-01).
8. El sistema registra un `AuditLog` con action `template_version_published`.
9. El sistema devuelve la versión publicada.

### Flujos alternos

**A1 — Ya publicada**
- En el paso 3, si `published_at IS NOT NULL`:
  - El sistema devuelve `DomainError(code="version_already_published")`.
  - No modifica nada.

**A2 — Sin placements**
- En el paso 4, si no hay `FieldPlacement`:
  - `DomainError(code="template_has_no_placements")`.

**A3 — Invariantes violadas al publicar**
- En el paso 5, si algún placement viola INV-03 o INV-09:
  - `DomainError` con la lista de violaciones.

### Postcondición
- La `TemplateVersion` está publicada e inmutable.
- Sus placements no se pueden modificar ni eliminar.
- Puede usarse para emitir certificados (US-05).

### Criterios de aceptación

```gherkin
# language: es
Característica: Publicación de versión de plantilla

  Antecedentes:
    Dado un Template "Diploma Python" con una TemplateVersion v1 en draft
    Y un FieldPlacement válido en v1

  Escenario: Publicación exitosa
    Cuando el administrador publica v1
    Entonces published_at no es nulo
    Y se registra un AuditLog con action="template_version_published"

  Escenario: No se puede publicar sin FieldPlacement
    Dado una TemplateVersion sin FieldPlacement
    Cuando el administrador intenta publicarla
    Entonces se lanza DomainError con código "template_has_no_placements"

  Escenario: No se puede publicar dos veces
    Dado una TemplateVersion ya publicada
    Cuando el administrador intenta publicarla otra vez
    Entonces se lanza DomainError con código "version_already_published"

  Escenario: No se puede modificar un placement después de publicar
    Dado una TemplateVersion publicada
    Y un FieldPlacement suyo
    Cuando se intenta modificar el FieldPlacement
    Entonces se lanza DomainError con código "immutable_after_publish"

  Escenario: No se puede eliminar un placement después de publicar
    Dado una TemplateVersion publicada
    Y un FieldPlacement suyo
    Cuando se intenta eliminar el FieldPlacement
    Entonces se lanza DomainError con código "immutable_after_publish"

  Escenario: Publicar activa la versión vigente
    Dado un Template "Diploma Python" del tipo "Curso Python"
    Cuando el administrador publica v1
    Entonces la versión vigente de "Curso Python" es v1

  Escenario: Revertir a una versión anterior sin duplicar
    Dado v1 y v2 publicadas del mismo tipo, con v2 vigente
    Cuando el administrador marca v1 como vigente
    Entonces la versión vigente es v1
    Y no se crea ninguna TemplateVersion nueva
    Y los certificados ya emitidos conservan su versión original

  Escenario: No se puede activar una versión en borrador
    Dado una TemplateVersion en draft
    Cuando el administrador intenta activarla
    Entonces se lanza DomainError con código "version_not_published"
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-04 |
| INV | INV-01 |
| Diagramas | Actividad TemplatePublish, Secuencia Seq_TemplatePublish |
| Tests integración | `test_publish_version_*`, `test_immutability_after_publish_*` |
| Tests API | `test_post_template_version_publish_*` |

---

## US-04 — Emitir certificados por lote

**Actor**: Administrador
**UC**: UC-05
**Invariantes**: INV-01, INV-06, INV-07, INV-08
**Diagramas**: Actividad "Emisión de lote", Secuencia "Emisión de lote"

### Precondición
- Existe un `Enrollment` en estado `ready`.
- Existe una `TemplateVersion` publicada para el `CertificateType` del Enrollment.
- Existe al menos un `PersonEnrollment` en estado `pending`.

### Flujo principal
1. El Administrador selecciona un `Enrollment` en estado `ready`.
2. El sistema valida los guards:
   - `enrollment.status == ready`.
   - Existe `TemplateVersion` publicada para el CertificateType.
   - Existe ≥1 `PersonEnrollment` en `pending`.
3. Si los guards pasan, el sistema cambia `enrollment.status = issuing`.
4. El sistema itera sobre los `PersonEnrollment` en `pending`:
   1. Si ya tiene `Certificate` → skip (idempotencia INV-06).
   2. El `SnapshotBuilder` construye el `data_snapshot` (INV-08):
      - `values`: valores resueltos de Person + row_data + system.
      - `template_version_id`.
      - `field_keys`: los campos usados.
      - `system_fields`: `issue_date`, `certificate_code`.
   3. El `RenderingService` renderiza el PDF:
      - Aplica `FieldPlacement` + `ParagraphFormat`.
      - Compone `ImagePlacement` (firma/sello/logo).
      - Determina `PdfComposer` (ReportLab o Overlay si presigned).
   4. El sistema calcula `pdf_sha256`.
   5. El sistema persiste el PDF vía `StorageAdapter`.
   6. El sistema crea `Certificate` con el snapshot y el hash.
   7. El sistema genera un `VerificationToken` opaco (INV-07).
   8. El sistema genera la imagen QR con URL `/verify/{token}`.
   9. El sistema inyecta el QR en el PDF (según `ImagePlacement` del QR).
   10. El sistema actualiza `pdf_sha256` con el hash final.
   11. El sistema marca el `PersonEnrollment` como `issued`.
   12. El sistema registra `AuditLog`.
5. El sistema calcula el resultado: `{ issued, errors, skipped }`.
6. Si no hay errores, `enrollment.status = issued`.
7. Si hay errores, `enrollment.status = issued` con advertencia (o permanece en `issuing`, según política).

### Flujos alternos

**A1 — Render falla para una fila**
- En el paso 4.3, si `RenderingService` lanza:
  - El `PersonEnrollment` pasa a `error` con `error_message`.
  - Se registra `AuditLog(action="issuance_failed")`.
  - El lote continúa con la siguiente fila.

**A2 — PersonEnrollment ya emitido**
- En el paso 4.1, si ya existe `Certificate`:
  - Se omite, no se re-emite.
  - Cuenta como `issued` en el reporte final.

**A3 — Guards fallan**
- En el paso 2, si algún guard falla:
  - `DomainError` con el código correspondiente.
  - No se cambia el estado de nada.

**A4 — Cancelación durante emisión**
- Si el Administrador cancela a mitad del lote:
  - Los `PersonEnrollment` ya emitidos permanecen `issued`.
  - Los pendientes permanecen `pending`.
  - El `enrollment` vuelve a `ready` (o se queda en `issuing` hasta decisión manual).

### Postcondición
- Existen `Certificate` con `data_snapshot` y `pdf_sha256`.
- Cada `Certificate` tiene su `VerificationToken`.
- Los `PersonEnrollment` procesados tienen `issued` o `error`.
- El `Enrollment` está en `issued` (o `issuing` con errores).
- Todo auditado.

### Criterios de aceptación

```gherkin
# language: es
Característica: Emisión de certificados por lote

  Antecedentes:
    Dado un Enrollment en estado ready
    Y una TemplateVersion publicada para su CertificateType
    Y 3 PersonEnrollment en estado pending

  Escenario: Emisión exitosa de todo el lote
    Cuando el administrador inicia la emisión
    Entonces se crean 3 Certificate
    Y cada Certificate tiene un VerificationToken
    Y cada PersonEnrollment pasa a issued
    Y el Enrollment pasa a issued
    Y se registran 3 AuditLog con action="certificate_issued"

  Escenario: Emisión es idempotente
    Dado un PersonEnrollment ya issued con su Certificate
    Cuando el administrador emite de nuevo el mismo lote
    Entonces no se crea un nuevo Certificate para ese PersonEnrollment
    Y el Certificate existente no cambia

  Escenario: Render determinista
    Dado un Certificate emitido con pdf_sha256="abc..."
    Cuando el sistema re-renderiza con el mismo data_snapshot y la misma TemplateVersion
    Entonces el pdf_sha256 resultante es "abc..."

  Escenario: Fallo de render aislado
    Dado un PersonEnrollment cuyo row_data no satisface un campo requerido
    Cuando el administrador emite el lote
    Entonces ese PersonEnrollment pasa a error
    Y los demás PersonEnrollment se emiten normalmente
    Y el reporte muestra 1 error y N-1 issued

  Escenario: No se puede emitir si el Enrollment no está ready
    Dado un Enrollment en estado draft
    Cuando el administrador intenta emitir
    Entonces se lanza DomainError con código "enrollment_not_ready"

  Escenario: No se puede emitir sin TemplateVersion publicada
    Dado un Enrollment ready sin TemplateVersion publicada
    Cuando el administrador intenta emitir
    Entonces se lanza DomainError con código "no_published_template"

  Escenario: El snapshot es autodescriptivo
    Dado un Certificate emitido
    Entonces data_snapshot tiene las claves "values", "field_keys",
      "system_fields", "template_version_id"
    Y "field_keys" lista exactamente los campos usados
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-05 |
| INV | INV-01, INV-06, INV-07, INV-08 |
| Diagramas | Actividad Issuance, Secuencia Seq_Issuance |
| Tests unitarios | `test_snapshot_builder_*`, `test_renderer_*`, `test_qr_generator_*` |
| Tests integración | `test_issuance_*`, `test_render_determinism_*` |
| Tests API | `test_post_enrollment_issue_*` |

---

## US-05 — Verificar certificados por DNI

**Actor**: Verificador anónimo
**UC**: UC-08
**Invariantes**: ninguna directa (usa estado derivado de Certificate)
**Diagramas**: Actividad "Verificación pública", Secuencia "Verificar por DNI"

### Precondición
- Ninguna (endpoint público).
- El buscador es **público** (sin autenticación).
- Rutas (RF-23): `/` es la home pública con buscador; `/verify` redirige (301) a `/`; `/verify/{token}` se mantiene para el QR.

### Flujo principal
1. El Verificador ingresa un DNI en el buscador de la **home pública (`/`)**.
2. El sistema aplica rate limiting por IP + por DNI.
3. El sistema valida el formato del DNI.
4. El sistema busca `Person` por DNI.
5. Si existe, obtiene todos los `Certificate` de esa Person (issued o revoked).
6. Para cada uno, deriva `is_revoked` (EXISTS en `CertificateRevocation`).
7. Devuelve una lista de `CertificateSummary`:
   - `certificate_type.name`
   - `certificate_code` (no PII)
   - `issued_at`
   - `status` (issued | revoked)
   - `token` (para ver el detalle)
8. Registra `AuditLog(action="verify_by_dni")`.

### Flujos alternos

**A1 — DNI con formato inválido**
- En el paso 3, si el formato es inválido:
  - `400 Bad Request`.
  - No se consulta la base de datos.

**A2 — Person no existe**
- En el paso 4, si no hay Person:
  - Devuelve `{ certificates: [] }` con 200 OK.
  - Registra `AuditLog(result="not_found")`.
  - **No se filtra** si el DNI existe o no (respuesta uniforme).

**A3 — Person existe sin certificados**
- Devuelve `{ certificates: [] }` con 200 OK.
- Registra `AuditLog(result="empty")`.

**A4 — Rate limit excedido**
- Devuelve `429 Too Many Requests`.
- No se consulta la base.

### Postcondición
- El Verificador ve la lista (posiblemente vacía).
- Todo queda auditado.

### Criterios de aceptación

```gherkin
# language: es
Característica: Verificación por DNI

  Escenario: DNI con un certificado
    Dado una Person con dni="12345678"
    Y un Certificate emitido para esa Person
    Cuando el verificador busca "12345678"
    Entonces la respuesta contiene 1 certificado
    Y el certificado tiene certificate_type.name
    Y el certificado tiene issued_at
    Y el certificado tiene status="issued"

  Escenario: DNI con varios certificados
    Dado una Person con 3 Certificate emitidos
    Cuando el verificador busca su DNI
    Entonces la respuesta contiene 3 certificados

  Escenario: DNI con un certificado revocado
    Dado un Certificate revocado
    Cuando el verificador busca el DNI del titular
    Entonces el certificado aparece con status="revoked"

  Escenario: DNI inexistente
    Cuando el verificador busca "00000000"
    Entonces la respuesta es { certificates: [] } con 200 OK

  Escenario: DNI con formato inválido
    Cuando el verificador busca "abc"
    Entonces la respuesta es 400 Bad Request

  Escenario: La respuesta no expone el DNI del titular
    Dado un Certificate emitido
    Cuando el verificador busca por DNI
    Entonces el payload NO contiene el campo "dni"
    Y el payload NO contiene el campo "full_name"

  Escenario: La búsqueda muestra una tabla con la información del certificado
    Dado una Person con un Certificate emitido
    Cuando el verificador busca su DNI
    Entonces ve una tabla con las columnas Certificado, Código, Emitido, Estado y Acciones
    Y ve el código del certificado y su estado en lenguaje claro

  Escenario: La búsqueda ofrece ver y descargar cada certificado
    Dado un resultado de búsqueda
    Cuando el verificador pulsa "Ver"
    Entonces el certificado se abre en un modal
    Y al pulsar "Descargar" se obtiene el PDF (application/pdf)

  Escenario: La búsqueda es responsiva
    Dado un resultado de búsqueda
    En pantallas pequeñas los resultados se muestran como tarjetas apiladas
    Y en pantallas grandes como tabla
    Y los filtros, el botón de exportar y la paginación se reorganizan sin scroll horizontal

  Escenario: La búsqueda pagina los resultados
    Dado un resultado con más certificados que el tamaño de página
    Cuando el verificador cambia el tamaño de página a 5, 10, 15, 20 o 100
    Entonces la tabla muestra solo esa cantidad de filas por página
    Y el pie indica "Página X de Y"

  Escenario: La búsqueda es accesible
    Cuando el verificador busca su DNI con resultados
    Entonces el número de resultados se anuncia en una región aria-live

  Escenario: La búsqueda permite filtrar por estado
    Dado un resultado con certificados vigentes y revocados
    Cuando el verificador filtra por estado "Revocado"
    Entonces solo ve los certificados revocados
    Y el contador refleja el total filtrado

  Escenario: La búsqueda permite filtrar por tipo
    Dado un resultado con certificados de dos tipos distintos
    Cuando el verificador filtra por un tipo
    Entonces solo ve los certificados de ese tipo

  Escenario: La búsqueda permite exportar a CSV
    Dado un resultado (posiblemente filtrado)
    Cuando el verificador pulsa "Exportar CSV"
    Entonces se descarga un CSV UTF-8 con las columnas del listado
    Y los valores con comas o comillas se escapan correctamente

  Escenario: Rate limiting
    Dado que el verificador hizo 61 requests en 1 minuto
    Cuando hace el request 62
    Entonces la respuesta es 429 Too Many Requests

  Escenario: La home pública muestra el buscador y el acceso administrativo
    Cuando el verificador abre /
    Entonces ve el buscador por DNI
    Y ve un enlace de footer "Acceso administrativo" hacia /admin
    Y el enlace es accesible (texto claro, foco visible, WCAG 2.2 AA)

  Escenario: /verify redirige a la home
    Cuando el verificador abre /verify
    Entonces la respuesta es un redirect 301 a /
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-08 |
| INV | — |
| Diagramas | Actividad Verification, Secuencia Seq_VerifyDNI |
| Tests integración | `test_verify_by_dni_*` |
| Tests API | `test_get_public_verify_dni_*` |

---

## US-06 — Verificar certificado por QR

**Actor**: Verificador anónimo
**UC**: UC-09
**Invariantes**: —
**Diagramas**: Actividad "Verificación pública", Secuencia "Verificar por QR"

### Precondición
- El Verificador tiene un QR con URL `/verify/{token}`.
- La consulta por QR es **pública** (sin autenticación).
- Rutas (RF-23): `/verify/{token}` permanece; `/verify` (sin token) redirige (301) a `/`.

### Flujo principal
1. El Verificador escanea el QR.
2. El navegador extrae el token de la URL.
3. El sistema aplica rate limiting.
4. El sistema valida el formato del token.
5. El sistema busca `VerificationToken` por token.
6. Si existe y no expiró:
   - Incrementa `scan_count`.
   - Obtiene el `Certificate` asociado.
   - Deriva `is_revoked`.
   - Devuelve `CertificateView`:
     - `certificate_type.name`
     - `issued_at`
     - `status`
      - Si revocado: `revoked_at`, `revocation.reason`.
      - Enlace de descarga pública `GET /public/certificates/{token}/download` (RF-15).
7. Registra `AuditLog(action="verify_by_qr")`.

### Flujos alternos

**A1 — Token inválido**
- Si no existe el token:
  - `404 Not Found` con mensaje uniforme.
  - No se filtra si el token existió alguna vez.

**A2 — Token expirado**
- Si `expires_at < now()`:
  - `410 Gone`.

**A3 — Certificado revocado**
- Si `is_revoked`:
  - Devuelve 200 OK con `status="revoked"` y datos de la revocación.
  - El token sigue siendo válido (la trazabilidad no se rompe).

**A4 — Rate limit excedido**
- `429 Too Many Requests`.

### Postcondición
- El Verificador ve el certificado (o el error).
- `scan_count` incrementado.
- Auditado.

### Criterios de aceptación

```gherkin
# language: es
Característica: Verificación por QR

  Escenario: Token válido
    Dado un VerificationToken válido para un Certificate
    Cuando el verificador accede a /verify/{token}
    Entonces la respuesta contiene certificate_type.name
    Y contiene issued_at
    Y contiene status="issued"
    Y scan_count se incrementa en 1

  Escenario: Token inexistente
    Cuando el verificador accede a /verify/token-invalido
    Entonces la respuesta es 404 Not Found
    Y el mensaje es genérico ("Certificado no encontrado")

  Escenario: Token expirado
    Dado un VerificationToken con expires_at en el pasado
    Cuando el verificador accede
    Entonces la respuesta es 410 Gone

  Escenario: Certificado revocado sigue siendo verificable
    Dado un Certificate revocado con su VerificationToken válido
    Cuando el verificador accede
    Entonces la respuesta es 200 OK
    Y status es "revoked"
    Y contiene revoked_at y revocation.reason

  Escenario: El interesado ve su certificado en un modal
    Dado un VerificationToken válido
    Cuando el verificador pulsa "Ver certificado"
    Entonces el sistema obtiene el PDF vía GET /public/certificates/{token}/download
    Y lo muestra en un modal, sin requerir sesión de administrador

  Escenario: El interesado descarga su certificado
    Dado un VerificationToken válido (aunque el Certificate esté revocado)
    Cuando el verificador pulsa "Descargar certificado"
    Entonces el sistema entrega el PDF (application/pdf) como adjunto
    Y no requiere autenticación

  Escenario: Token inválido no permite descargar
    Cuando el verificador pide GET /public/certificates/token-invalido/download
    Entonces la respuesta es 404 con code="token_not_found"

  Escenario: El QR apunta a la página de verificación del frontend
    Dado un certificado emitido con PUBLIC_BASE_URL=http://localhost:3000
    Entonces el QR codifica http://localhost:3000/verify/{token}

  Escenario: La respuesta no expone el DNI del titular
    Dado un Certificate emitido
    Cuando el verificador accede por QR
    Entonces el payload NO contiene "dni" ni "full_name"

  Escenario: /verify sin token redirige a la home
    Cuando el verificador abre /verify sin token
    Entonces la respuesta es un redirect 301 a /
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-09 |
| INV | INV-07 |
| Diagramas | Actividad Verification, Secuencia Seq_VerifyQR |
| Tests integración | `test_verify_by_token_*` |
| Tests API | `test_get_public_verify_token_*` |

---

## US-07 — Revocar certificado

**Actor**: Administrador
**UC**: UC-06
**Invariantes**: —
**Diagramas**: Estados Certificate

### Precondición
- Existe un `Certificate` emitido y no revocado.

### Flujo principal
1. El Administrador selecciona el `Certificate`.
2. Ingresa motivo y confirma.
3. El sistema valida que no exista ya una revocación.
4. El sistema inserta `CertificateRevocation` con `reason`, `revoked_at`, `revoked_by`.
5. El sistema registra `AuditLog(action="certificate_revoked")`.
6. La verificación pública del certificado ahora muestra `status="revoked"`.

### Flujos alternos

**A1 — Certificado ya revocado**
- Si ya existe `CertificateRevocation`:
  - `DomainError(code="already_revoked")`.

**A2 — Certificado inexistente**
- `404 Not Found`.

### Postcondición
- El certificado está revocado (estado derivado).
- El `VerificationToken` sigue válido y resuelve, pero indica revocación.
- Auditado.

### Criterios de aceptación

```gherkin
# language: es
Característica: Revocación de certificado

  Escenario: Revocación exitosa
    Dado un Certificate emitido sin revocación
    Cuando el administrador lo revoca con motivo "Error en datos"
    Entonces se crea una CertificateRevocation
    Y la verificación por QR del certificado muestra status="revoked"
    Y se registra AuditLog(action="certificate_revoked")

  Escenario: No se puede revocar dos veces
    Dado un Certificate ya revocado
    Cuando el administrador intenta revocarlo otra vez
    Entonces se lanza DomainError con código "already_revoked"

  Escenario: El QR sigue resolviendo después de revocar
    Dado un Certificate revocado
    Y su VerificationToken vigente
    Cuando el verificador escanea el QR
    Entonces la respuesta es 200 OK
    Y status es "revoked"
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-06 |
| INV | — |
| Diagramas | Estados Certificate |
| Tests integración | `test_revocation_*` |
| Tests API | `test_post_certificate_revoke_*` |

---

## US-08 — Consultar auditoría

**Actor**: Administrador
**UC**: UC-07

### Flujo principal
1. El Administrador accede al panel de auditoría.
2. Filtra por tipo de acción, fecha o entidad.
3. El sistema devuelve los `AuditLog` paginados.

### Criterios de aceptación

```gherkin
# language: es
Característica: Consulta de auditoría

  Escenario: Listar auditoría con filtros
    Dado 100 AuditLog de distintas acciones
    Cuando el administrador filtra por action="certificate_issued"
    Entonces la respuesta contiene solo los AuditLog con esa acción

  Escenario: Paginación
    Dado 100 AuditLog
    Cuando el administrador pide la página 2 con page_size=20
    Entonces recibe 20 registros
    Y los metadatos indican total=100, page=2
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-07 |
| Tests API | `test_get_audit_log_*` |

---

## US-09 — Gestionar tipos de certificado

**Actor**: Administrador
**UC**: UC-01

### Flujo principal
1. El Administrador crea un `CertificateType` con `name` y `description` (el `code` **no** se ingresa).
2. El sistema **autogenera** el `code` con formato `CT-{YYYY}-{NNNN}` (ADR-019) y garantiza su unicidad.
3. El Administrador agrega `FieldDefinition` al tipo.
4. El sistema valida `(certificate_type_id, key)` único.
5. El Administrador puede desactivar un tipo (`active=false`) pero no eliminarlo si tiene emisiones.

### Criterios de aceptación

```gherkin
# language: es
Característica: Gestión de tipos de certificado

  Escenario: Crear tipo con code autogenerado
    Cuando el administrador crea CertificateType name="Python"
    Entonces se persiste
    Y el code tiene el formato "CT-{YYYY}-{NNNN}"
    Y el code es único

  Escenario: Code ignorado si el cliente lo envía
    Cuando el administrador crea CertificateType name="Python" code="PY"
    Entonces la creación NO falla
    Y el code persistido NO es "PY"
    Y cumple el formato autogenerado

  Escenario: Desactivar tipo con emisiones
    Dado un CertificateType con emisiones
    Cuando el administrador lo desactiva
    Entonces active=false
    Pero el tipo sigue existiendo

  Escenario: No eliminar tipo con emisiones
    Dado un CertificateType con emisiones
    Cuando el administrador intenta eliminarlo
    Entonces se lanza DomainError con código "type_has_issuances"

  Escenario: Gestionar campos del tipo desde la UI
    Dado el detalle de edición de un CertificateType sin campos
    Cuando el administrador pulsa "Agregar campos base"
    Entonces se crean los FieldDefinition DNI, Nombre y Email (source=person)
    Y se listan en el tipo
    Y el formulario de alta de asistente y la plantilla XLSX ya muestran esos campos
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-01 |
| Tests API | `test_certificate_type_*` |
| Tests UI | `FieldsManager.test.tsx` |

---

## US-10 — Enviar certificados por email

**Actor**: Administrador
**UC**: UC-10
**Invariantes**: INV-10
**Diagramas**: Actividad "Envío por email" (nuevo), Secuencia Seq_SendEmails

### Precondición
- Existe un `Enrollment` en estado `issued` (o `issuing` con certificados ya emitidos).
- Existen `Certificate` en estado `issued` con su `VerificationToken`.
- Existe configuración SMTP activa (host, puerto, usuario, app password, remitente).

### Flujo principal
1. El Administrador abre el detalle del `Enrollment` y pulsa "Enviar certificados".
2. El sistema verifica que exista configuración SMTP activa.
3. El sistema selecciona los `Certificate` en estado `issued` (opcional: `only_pending`, `certificate_ids`).
4. Para cada certificado:
   1. Resuelve el email del participante (`Person.email`).
   2. Si no hay email → `skipped` con motivo `missing_email`.
   3. Si ya fue enviado a ese email y no hay `force` → `skipped` con motivo `already_sent`.
   4. Compone un correo HTML profesional (logo y nombre de la entidad, botón con el **enlace de verificación** `{PUBLIC_BASE_URL}/verify/{token}`) con remitente = nombre de la entidad. No adjunta el PDF (RN-22.5, T-225).
   5. Envía vía SMTP y registra `EmailLog` (`sent` o `error`).
5. El sistema acumula `{ sent, skipped, errors, error_details[] }`.
6. El sistema registra `AuditLog(action="certificates_emailed")`.
7. El sistema devuelve el `BatchResult` y refresca la lista de participantes.

### Flujos alternos

**A1 — Sin configuración SMTP**
- En el paso 2, si no hay configuración activa → `DomainError(code="email_not_configured")` → 409.

**A2 — Rate limit de envío excedido**
- Si se supera `EMAIL_RATE_LIMIT_PER_MIN` o `EMAIL_RATE_LIMIT_PER_DAY` → 429 con `Retry-After`.

**A3 — Lote grande (fase 2)**
- Si el volumen lo requiere (lote supera el umbral configurado), puede encolarse en Celery (fase 2) y responder `202 Accepted` con `job_id`. **En fase 1, el envío es síncrono con timeout.**

**A4 — `force=true`**
- Con `force=true`, se reenvían incluso los `already_sent` (excepto revocados); todo queda auditado.

### Postcondición
- Existe un `EmailLog` por cada intento (inmutable, INV-10).
- El envío **no** cambia el estado de los `Certificate`.
- Todo queda auditado.

### Criterios de aceptación

```gherkin
# language: es
Característica: Envío de certificados por email

  Antecedentes:
    Dado un Enrollment issued con 3 Certificate issued
    Y configuración SMTP activa

  Escenario: Envío exitoso a N participantes
    Cuando el administrador envía los certificados
    Entonces se envían 3 correos
    Y se registran 3 EmailLog con status="sent"
    Y se registra AuditLog(action="certificates_emailed")
    Y cada correo contiene el enlace /verify/{token}

  Escenario: Skip por falta de email
    Dado un participante sin email
    Cuando el administrador envía los certificados
    Entonces ese certificado se marca skipped con motivo "missing_email"
    Y no se envía correo para ese certificado

  Escenario: Idempotencia
    Dado un certificado ya enviado a "a@example.com"
    Cuando el administrador envía de nuevo sin force
    Entonces ese certificado se marca skipped con motivo "already_sent"
    Y no se envía un segundo correo

  Escenario: Error por destinatario aislado
    Dado un destinatario cuyo envío SMTP falla
    Cuando el administrador envía los certificados
    Entonces ese EmailLog queda con status="error"
    Y los demás correos se envían normalmente
    Y el BatchResult muestra errors=1 y sent=N-1

  Escenario: Sin configuración SMTP
    Dado que no hay configuración SMTP activa
    Cuando el administrador intenta enviar
    Entonces la respuesta es 409 con código "email_not_configured"

  Escenario: Rate limit excedido
    Dado que el administrador superó EMAIL_RATE_LIMIT_PER_MIN
    Cuando intenta enviar
    Entonces la respuesta es 429 con header Retry-After
```

### Trazabilidad

| Tipo | Referencia |
|---|---|
| UC | UC-10 |
| INV | INV-10 |
| Diagramas | Actividad SendEmails, Secuencia Seq_SendEmails |
| Tests unitarios | `test_email_message_builder_*` |
| Tests integración | `test_send_emails_*`, `test_email_rate_limit`, `test_email_log_recorded` |
| Tests API | `test_post_enrollment_send_emails_*` |

---

## US-11 — Personalizar la apariencia

**Actor**: Administrador

### Flujo principal
1. El Administrador abre la configuración de identidad visual.
2. Elige el color primario y, si quiere, sube un logo.
3. El sistema valida el color y lo aplica a las páginas del panel y públicas.

### Trazabilidad
RF-24, INV-13

---

## US-12 — Configurar la identidad institucional

**Actor**: Administrador

### Flujo principal
1. El Administrador abre `/admin/settings/institution`.
2. Define nombre de la entidad, autor de los PDF, correo y datos de contacto.
3. Revisa la vista previa del correo y guarda.
4. El sistema usa esos datos en certificados, correos, pie y título.

### Trazabilidad
RF-25

---

## US-13 — Autorizar la emisión con una orden firmada con el DNI electrónico

**Actor**: Administrador (firmante autorizado)
**UC**: UC-11
**Invariantes**: INV-15, INV-16

### Flujo principal
1. Con la promoción lista, el Administrador pulsa "Crear orden de emisión" y define cuántas firmas se requieren (1 a 4) y sus cargos.
2. El sistema genera el PDF de la orden (resumen de la promoción y su `data_root`) y la deja en espera.
3. Cada firmante descarga el PDF, lo firma con su DNIe (ReFirma PDF u otra herramienta PAdES) y lo sube. Es un solo archivo y un solo PIN por firmante, sin importar cuántos certificados haya.
4. El sistema valida cada firma (cadena, vigencia, revocación, firmante autorizado, perfil) y muestra "n de N firmas".
5. Con todas las firmas, la orden queda autorizada y el Administrador pulsa Emitir: el sistema genera los certificados automáticamente, como hoy.
6. Cada certificado queda ligado a la orden con su prueba de pertenencia; la verificación pública lo muestra.

### Flujos alternos
- **A1 Sin lector, sin DNIe o sin herramienta de firma**: se desactiva `signed_order_required` y se emite con el sello visual (RN-26.2).
- **A2 PIN bloqueado**: la herramienta de firma lo avisa; solo RENIEC lo desbloquea.
- **A3 Firmante no autorizado o certificado inválido**: se rechaza la firma y se audita (INV-16).
- **A4 La promoción cambia con la orden en espera o autorizada**: la orden se anula y hay que crear otra (INV-15).
- **A5 Un firmante falta**: la orden queda en espera; las firmas importadas se conservan.

### Trazabilidad
RF-26, RNF-46, ADR-027

---

## Resumen de trazabilidad UC ↔ US ↔ Invariantes

| UC | US | Invariantes | Prioridad |
|---|---|---|---|
| UC-01 | US-09 | INV-05 (indirecta) | Media |
| UC-02 | US-01 | INV-04, INV-05 | **Alta** |
| UC-03 | US-02 | INV-03, INV-09 | **Alta** |
| UC-04 | US-03 | INV-01 | **Alta** |
| UC-05 | US-04 | INV-01, INV-06, INV-07, INV-08 | **Crítica** |
| UC-06 | US-07 | — | Media |
| UC-07 | US-08 | — | Baja |
| UC-08 | US-05 | — | **Alta** |
| UC-09 | US-06 | INV-07 | **Alta** |
| UC-10 | US-10 | INV-10 | Media |
| — | US-11 | INV-13 | Baja |
| — | US-12 | — | Media |
| UC-11 | US-13 | INV-15, INV-16 | **Alta** |

**Orden de implementación (TDD)**:
1. US-09 (tipos) — desbloquea todo.
2. US-01 (Excel) — desbloquea emisión.
3. US-02 (diseño plantilla).
4. US-03 (publicar).
5. US-04 (emisión) — núcleo del sistema.
6. US-05 y US-06 (verificación).
7. US-07 (revocación).
8. US-08 (auditoría).
9. US-10 (email) — Iteración 9 (post-F7).