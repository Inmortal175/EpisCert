# Invariantes del Sistema

**Convenciones**:
- Los invariantes tienen ID estable (`INV-NN`).
- Se escriben en Gherkin en español, con términos técnicos en inglés.
- Cada invariante se traduce en al menos un test.
- INV-02 está marcada como **obsoleta** y se conserva para trazabilidad histórica.

---

## INV-01 — Una TemplateVersion publicada es inmutable

```gherkin
# language: es
Característica: Inmutabilidad de TemplateVersion publicada
  Para preservar la verificabilidad de certificados ya emitidos
  Como sistema
  Necesito que una vez publicada una versión, su diseño no cambie

  Antecedentes:
    Dado un Template "Diploma Curso Python"
    Y una TemplateVersion v1 en estado draft

  Escenario: Publicar una versión la marca como inmutable
    Cuando el administrador publica la versión v1
    Entonces TemplateVersion.published_at no es nulo
    Y cualquier intento de modificar sus FieldPlacement falla con DomainError
    Y cualquier intento de modificar sus ImagePlacement falla con DomainError
    Y cualquier intento de eliminar sus FieldPlacement falla con DomainError

  Escenario: Se puede clonar una versión publicada para crear una nueva
    Dado que TemplateVersion v1 está publicada
    Cuando el administrador crea una nueva versión v2 a partir de v1
    Entonces v2 tiene published_at nulo
    Y v2 tiene los mismos FieldPlacement e ImagePlacement que v1
    Y modificar v2 no afecta a v1

  Escenario: Publicar dos veces la misma versión falla
    Dado que TemplateVersion v1 está publicada
    Cuando el administrador intenta publicar v1 otra vez
    Entonces se lanza DomainError con código "version_already_published"
```

**Implementación**: trigger PostgreSQL + validación en `TemplateVersion.publish()`.

---

## INV-02 — [OBSOLETA] Coherencia de certificate_type_id en Certificate

**Estado**: eliminada al refactorizar el E-R a v3.
**Motivo**: `Certificate` ya no almacena `certificate_type_id`; se deriva por `TemplateVersion → Template`. Al no existir la columna, no puede haber incoherencia.
**Lección**: las redundancias se eliminan, no se protegen con invariantes. Si un invariante existe solo porque hay redundancia estructural, la solución correcta es quitar la redundancia.

---

## INV-03 — Los ratios de placement son válidos

```gherkin
# language: es
Característica: Validación de coordenadas de placement
  Para garantizar que ningún campo se salga del lienzo
  Como sistema
  Necesito validar los ratios en [0,1] y que no excedan el área

  Esquema del escenario: Ratios fuera de rango son rechazados
    Dado un FieldPlacement con <campo> = <valor>
    Cuando el sistema valida el placement
    Entonces se lanza ValidationError con código "ratio_out_of_bounds"

    Ejemplos:
      | campo     | valor |
      | x_ratio   | -0.01 |
      | x_ratio   |  1.01 |
      | y_ratio   | -0.50 |
      | w_ratio   |  2.00 |
      | h_ratio   | -1.00 |

  Esquema del escenario: Ratios que exceden el lienzo son rechazados
    Dado un FieldPlacement con x_ratio=<x>, w_ratio=<w>
    Cuando el sistema valida el placement
    Entonces se lanza ValidationError con código "placement_exceeds_canvas"

    Ejemplos:
      | x    | w   |
      | 0.80 | 0.30 |
      | 0.99 | 0.02 |
      | 0.50 | 0.51 |

  Escenario: Ratios válidos son aceptados
    Dado un FieldPlacement con x_ratio=0.10, y_ratio=0.20, w_ratio=0.40, h_ratio=0.05
    Cuando el sistema valida el placement
    Entonces la validación pasa sin errores
```

**Implementación**: `CHECK` en PostgreSQL + validación en `FieldPlacement.clean()`. Doble capa.

---

## INV-04 — PersonEnrollment única por (Enrollment, Person)

```gherkin
# language: es
Característica: Unicidad de inscripción
  Para evitar duplicar personas en una misma promoción
  Como sistema
  Necesito que (enrollment, person) sea único

  Antecedentes:
    Dado un Enrollment "Promoción 2025-1"
    Y una Person con dni "12345678"

  Escenario: Insertar dos veces la misma combinación falla
    Dado un PersonEnrollment existente de (Promoción 2025-1, 12345678)
    Cuando el sistema intenta crear otro PersonEnrollment con la misma combinación
    Entonces se lanza IntegrityError
    Y el mensaje indica "unique_enrollment_person"

  Escenario: Cargar el mismo Excel dos veces no duplica inscripciones
    Dado un Excel con 100 filas ya procesado exitosamente
    Cuando el administrador sube el mismo Excel otra vez
    Entonces el sistema detecta el mismo file_sha256
    Y no se crea ningún PersonEnrollment nuevo
    Y la respuesta devuelve el reporte del batch anterior
```

**Implementación**: `UniqueConstraint(fields=["enrollment", "person"])` + idempotencia por SHA-256.

**Nota (ADR-015)**: la restricción es un **índice único parcial** que excluye
las filas `skipped` (`WHERE status != 'skipped'`). Así una fila duplicada
dentro del mismo Excel puede registrarse como `skipped` conservando la
`person` (trazabilidad, US-01), sin violar INV-04 para filas no-skipped.

---

## INV-05 — Person única por DNI (upsert)

```gherkin
# language: es
Característica: Identidad única por DNI
  Para que una misma persona no se duplique en el sistema
  Como sistema
  Necesito que el DNI sea la clave natural

  Escenario: Crear Person nueva cuando el DNI no existe
    Dado que no existe ninguna Person con dni "87654321"
    Cuando el sistema procesa una fila con dni "87654321"
    Entonces se crea una nueva Person
    Y la Person tiene los datos de la fila

  Escenario: Reutilizar Person existente cuando el DNI ya existe
    Dado que existe una Person con dni "87654321" y full_name "María Quispe"
    Cuando el sistema procesa una fila con dni "87654321" y full_name "María Quispe Fernández"
    Entonces no se crea una nueva Person
    Y la Person existente conserva su id
    Y NO se actualiza el full_name automáticamente

  Escenario: Intentar crear Person con DNI duplicado falla
    Dado que existe una Person con dni "87654321"
    Cuando se intenta crear otra Person con el mismo dni
    Entonces se lanza IntegrityError
```

**Implementación**: `UniqueConstraint(fields=["dni"])` + `PersonResolver.upsert()` que hace `get_or_create`.

---

## INV-06 — Certificate nace de PersonEnrollment pending (idempotencia)

```gherkin
# language: es
Característica: Emisión idempotente
  Para que reintentar una emisión no duplique certificados
  Como sistema
  Necesito que un PersonEnrollment tenga a lo sumo un Certificate

  Escenario: Emitir un PersonEnrollment pending crea un Certificate
    Dado un PersonEnrollment en estado pending
    Y una TemplateVersion publicada
    Cuando IssuanceService.issue() procesa el PersonEnrollment
    Entonces se crea un Certificate
    Y el PersonEnrollment pasa a estado issued
    Y el Certificate tiene un VerificationToken asociado

  Escenario: Re-emitir un PersonEnrollment issued no crea otro Certificate
    Dado un PersonEnrollment ya issued con su Certificate
    Cuando IssuanceService.issue() se ejecuta de nuevo
    Entonces no se crea un nuevo Certificate
    Y el Certificate existente se mantiene intacto

  Escenario: Emitir un PersonEnrollment en estado error es permitido si se corrige
    Dado un PersonEnrollment en estado error
    Y el administrador corrige los datos requeridos
    Y el PersonEnrollment vuelve a pending
    Cuando IssuanceService.issue() lo procesa
    Entonces se crea un Certificate
    Y el estado cambia a issued

  Escenario: No se puede emitir si el Enrollment no está en issuing
    Dado un Enrollment en estado draft
    Cuando IssuanceService.issue() intenta emitir
    Entonces se lanza DomainError con código "enrollment_not_issuing"
```

**Implementación**: `OneToOneField` de Certificate a PersonEnrollment + guard en `IssuanceService`.

---

## INV-07 — VerificationToken opaco y único

```gherkin
# language: es
Característica: Token de verificación opaco
  Para no filtrar información del titular en el QR
  Como sistema
  Necesito que el token sea opaco, único y con entropía suficiente

  Escenario: El token es generado con al menos 32 bytes de entropía
    Cuando el sistema genera un VerificationToken
    Entonces el token tiene al menos 43 caracteres (base64url de 32 bytes)
    Y el token no contiene el DNI del titular
    Y el token no contiene el certificate_id en claro

  Escenario: Dos tokens generados nunca colisionan
    Dado que el sistema genera 10000 tokens
    Entonces todos los tokens son únicos

  Escenario: El token es único en la base de datos
    Dado un VerificationToken existente con token "abc..."
    Cuando se intenta insertar otro VerificationToken con el mismo token
    Entonces se lanza IntegrityError
```

**Implementación**: `secrets.token_urlsafe(32)` + `UniqueConstraint(fields=["token"])`.

---

## INV-08 — data_snapshot autodescriptivo

```gherkin
# language: es
Característica: Snapshot autodescriptivo
  Para poder re-renderizar un certificado años después sin depender de la BD
  Como sistema
  Necesito que el data_snapshot sea autosuficiente

  Escenario: El snapshot incluye metadatos de trazabilidad
    Cuando IssuanceService construye un data_snapshot
    Entonces el snapshot tiene la clave "template_version_id"
    Y el snapshot tiene la clave "field_keys" con la lista de campos usados
    Y el snapshot tiene la clave "system_fields" con issue_date y certificate_code
    Y el snapshot tiene la clave "values" con los valores concretos

  Escenario: Re-renderizar con el snapshot produce el mismo PDF
    Dado un Certificate con su data_snapshot
    Y su TemplateVersion (aunque haya nuevas versiones publicadas)
    Cuando RenderingService.render() usa esos datos
    Entonces el sha256 del PDF resultante coincide con pdf_sha256 del Certificate
```

**Implementación**: `SnapshotBuilder.build()` incluye metadatos + test de determinismo.

---

## INV-09 — Coherencia entre FieldPlacement, Template y CertificateType

```gherkin
# language: es
Característica: Coherencia de tipos en placements
  Para que un campo no se coloque en una plantilla de otro CertificateType
  Como sistema
  Necesito validar la coherencia entre tipos

  Antecedentes:
    Dado un CertificateType "Curso Python"
    Y otro CertificateType "Curso Java"
    Y un Template del CertificateType "Curso Python"
    Y una TemplateVersion publicada
    Y un FieldDefinition del CertificateType "Curso Java"

  Escenario: Insertar un FieldPlacement incoherente falla
    Cuando el sistema intenta crear un FieldPlacement
      con ese FieldDefinition y esa TemplateVersion
    Entonces se lanza ValidationError con código "field_definition_wrong_type"
    Y no se persiste el placement

  Escenario: Insertar un FieldPlacement coherente es exitoso
    Dado un FieldDefinition del CertificateType "Curso Python"
    Cuando el sistema crea un FieldPlacement con ese FieldDefinition y esa TemplateVersion
    Entonces el placement se persiste correctamente
```

**Implementación**: trigger PostgreSQL + `PlacementValidator.validate_coherence()`. Test obligatorio porque es un invariante semántico (no estructural).

---

## INV-10 — EmailLog inmutable

**Justificación**: auditoría de envíos (RNF-41, ISO 27001 A.8.15). Un registro de envío no debe poder alterarse ni borrarse.

```gherkin
# language: es
Característica: Inmutabilidad del registro de envíos por email
  Para preservar la trazabilidad de lo enviado
  Como sistema
  Necesito que un EmailLog creado no se modifique ni elimine

  Antecedentes:
    Dado un EmailLog creado con status "sent"

  Escenario: Un EmailLog no se puede modificar
    Cuando se intenta actualizar su status, destinatario o certificate_id
    Entonces la operación falla con IntegrityError

  Escenario: Un EmailLog no se puede eliminar
    Cuando se intenta eliminar el EmailLog
    Entonces la operación falla con IntegrityError
```

**Campos del `EmailLog`**: `id`, `certificate_id`, `email`, `status` (`sent` | `error` | `skipped`), `sent_at`, `reason`/`error` (motivo: `missing_email`, `already_sent`, error SMTP), `created_at`.

**Implementación**: trigger PostgreSQL `BEFORE UPDATE OR DELETE` + repositorio de solo inserción.

---

## INV-11 — CertificateType.code único y autogenerado

**Justificación**: RF-01. Evitar colisiones y errores humanos; el `code` lo asigna el servidor.

```gherkin
# language: es
Característica: Código autogenerado de CertificateType
  Para evitar colisiones y errores humanos
  Como sistema
  Necesito que el code se genere en el servidor y sea inmutable

  Escenario: Al crear un CertificateType se autogenera el code
    Cuando el sistema crea un CertificateType con name "Python"
    Entonces el code cumple el formato ^CT-\d{4}-\d{4}$
    Y el code es único

  Escenario: Si el cliente envía code, se ignora
    Cuando el administrador crea un CertificateType con name "Python" y code "PY"
    Entonces la creación NO falla
    Y el code persistido NO es "PY"
    Y cumple el formato autogenerado

  Escenario: El code no se puede modificar tras la creación
    Dado un CertificateType con code "CT-2025-0001"
    Cuando se intenta cambiar su code
    Entonces la operación falla

  Escenario: La secuencia es anual
    Dado que ya existe "CT-2025-0003"
    Cuando se crea un nuevo CertificateType en 2025
    Entonces su code es "CT-2025-0004"
    Y uno creado en 2026 tiene code "CT-2026-0001"
```

**Implementación**: `UniqueConstraint(fields=["code"])` + `CertificateTypeService.create()` que usa la tabla **`CertificateTypeSequence(year, last_value)`** con `SELECT ... FOR UPDATE` (nunca `SELECT MAX(code)+1`) y **retry** ante colisión de carrera. El reinicio anual ocurre al no existir fila del nuevo año (se crea con `last_value=0`). El serializer de escritura **no** acepta `code`.

---

## INV-12 — EmailSettings singleton + credencial cifrada

**Justificación**: RF-22, RNF-40, ISO 27001 A.8.24. Una sola configuración SMTP y contraseña cifrada en reposo.

```gherkin
# language: es
Característica: Configuración SMTP única y segura
  Para proteger la credencial y evitar configuraciones divergentes
  Como sistema
  Necesito una sola fila de EmailSettings con password cifrado

  Escenario: El password se almacena cifrado
    Cuando el administrador guarda la configuración SMTP con password "app-password"
    Entonces la columna almacenada NO contiene "app-password" en claro
    Y el sistema puede descifrarla para enviar correos

  Escenario: Solo puede existir una fila de EmailSettings
    Dado que existe una fila de EmailSettings
    Cuando se guarda de nuevo la configuración
    Entonces se actualiza la fila existente (upsert)
    Y el conteo de EmailSettings es 1

  Escenario: El password nunca se expone en la API
    Dado EmailSettings configurado
    Cuando se consulta GET /email-settings
    Entonces la respuesta NO contiene el campo "password"
    Y expone "configured": true
```

**Implementación**: tabla singleton con `id = SmallIntegerField(primary_key=True, default=1)` + `CheckConstraint(id=1)` + cifrado **Fernet** (clave maestra de 32 bytes; ver ADR-021).

---

## INV-13 — Tema visual único y legible

**Justificación**: RF-24, ADR-024. Una sola configuración visual, con color válido y texto legible sobre él.

```gherkin
# language: es
Característica: Tema visual único
  Escenario: Solo existe una configuración
    Cuando se intenta crear una segunda fila de ThemeSettings
    Entonces la base de datos la rechaza

  Escenario: El color primario es válido y legible
    Cuando el administrador guarda un color que no es "#RRGGBB"
    Entonces el sistema lo rechaza
    Y el color del texto sobre el primario se calcula por luminancia
```

---

## INV-14 — AuditLog inmutable

**Justificación**: RF-14, RNF-09, ISO 27001 A.8.15. Un registro de auditoría no se modifica ni se borra.

```gherkin
# language: es
Característica: Auditoría inmutable
  Escenario: No se puede alterar un registro
    Dado un registro de auditoría existente
    Cuando se intenta actualizarlo o borrarlo
    Entonces la base de datos rechaza la operación con "audit_log_immutable"
```

---

## INV-15 — Una orden autorizada es inmutable y ata la emisión

**Justificación**: RF-26, RN-26.5, RN-26.9, RN-26.10, RN-26.16..RN-26.19. La orden de emisión firmada con DNIe no se modifica una vez autorizada, solo se acepta la siguiente firma en orden (de 1 a 4), y ningún certificado se emite fuera de la orden cuando esta es obligatoria.

```gherkin
# language: es
Característica: Orden de emisión firmada
  Escenario: No se firma una orden ya autorizada
    Dado una orden con todas sus firmas (N de N)
    Cuando se intenta firmar de nuevo
    Entonces el sistema lo rechaza con "order_already_authorized"

  Escenario: Solo se acepta la siguiente firma en orden
    Dado una orden con 2 de 3 firmas
    Cuando se intenta firmar el espacio 1 de nuevo o el espacio 4
    Entonces el sistema lo rechaza con "signature_slot_out_of_order"

  Escenario: El mismo firmante no firma dos espacios
    Cuando el mismo Signer intenta firmar otro espacio de la misma orden
    Entonces el sistema lo rechaza con "signer_already_signed"

  Escenario: El número de firmas requeridas está acotado
    Cuando se crea una orden con 0 o más de 4 firmas requeridas
    Entonces el sistema la rechaza con "invalid_required_signatures"

  Escenario: Solo se guarda un PDF cuya firma verifica
    Dado una firma importada cuyo PDF no verifica (ByteRange, resumen o cadena)
    Entonces el PDF no se guarda y la orden conserva sus firmas anteriores

  Escenario: Cambiar la promoción anula la orden
    Dado una orden en espera o autorizada
    Cuando cambian los participantes, los campos o la plantilla
    Entonces la orden queda anulada y no habilita la emisión

  Escenario: Sin orden autorizada no se emite cuando es obligatoria
    Dado signed_order_required activo
    Cuando se intenta emitir sin una orden autorizada
    Entonces el sistema lo rechaza con "signed_order_required"

  Escenario: Un certificado debe pertenecer al lote firmado
    Cuando la hoja recalculada de un participante no coincide con el data_root
    Entonces esa fila falla con "order_data_mismatch" y no se emite
```

---

## INV-16 — Solo firma un firmante autorizado con certificado válido

**Justificación**: RF-26, RN-26.6, RN-26.8. La firma exige un `Signer` registrado (DNI único) y un certificado X.509 de RENIEC vigente, no revocado y con uso de clave adecuado.

```gherkin
# language: es
Característica: Firmante autorizado
  Escenario: DNIe válido pero no registrado
    Cuando firma un DNIe cuyo DNI no está en la lista de firmantes
    Entonces se rechaza con "signer_not_authorized"

  Escenario: Certificado inválido
    Cuando el certificado está vencido, revocado, de una raíz no confiable o sin uso de firma
    Entonces se rechaza con "signer_certificate_invalid"

  Escenario: Un DNI solo puede registrarse una vez
    Cuando se registra un segundo Signer con el mismo DNI
    Entonces la base de datos lo rechaza
```

---

## Resumen de invariantes

| ID | Descripción | Capa de enforcement | Test |
|---|---|---|---|
| INV-01 | TemplateVersion publicada inmutable | DB trigger + dominio | ✅ |
| INV-02 | [OBSOLETA] Coherencia certificate_type_id | N/A | N/A |
| INV-03 | Ratios de placement válidos | DB CHECK + dominio | ✅ |
| INV-04 | PersonEnrollment única por (Enrollment, Person) | DB UNIQUE | ✅ |
| INV-05 | Person única por DNI | DB UNIQUE + resolver | ✅ |
| INV-06 | Emisión idempotente por PersonEnrollment | DB UNIQUE + servicio | ✅ |
| INV-07 | VerificationToken opaco y único | DB UNIQUE + generador | ✅ |
| INV-08 | data_snapshot autodescriptivo | Servicio + test | ✅ |
| INV-09 | Coherencia de tipos en placements | DB trigger + validador | ✅ |
| INV-10 | EmailLog inmutable | DB trigger + repo insert-only | ✅ |
| INV-11 | CertificateType.code único y autogenerado | DB UNIQUE + service (secuencia) | ✅ |
| INV-12 | EmailSettings singleton + password cifrado | DB unique + cifrado Fernet | ✅ |
| INV-13 | Tema visual único y legible | DB CHECK + validador | ✅ |
| INV-14 | AuditLog inmutable | DB trigger | ✅ |
| INV-15 | Orden de emisión autorizada inmutable y que ata la emisión | Servicio + dominio | ⏳ |
| INV-16 | Solo firma un firmante autorizado con certificado válido | DB UNIQUE + dominio | ⏳ |