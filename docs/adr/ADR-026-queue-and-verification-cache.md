# ADR-026 — Cola de emisión (Celery) y caché de verificación (Redis)

**Estado**: Aceptado
**Fecha**: 2026-12-08
**Decisores**: Arquitecto, Producto
**Requisitos afectados**: RF-09 (RN-09.12..RN-09.17), RF-11 (RN-11.11..RN-11.14),
RF-12 (RN-12.7), RF-15 (RN-15.6, RN-15.7), RNF-01, RNF-02, RNF-15, RNF-25
**Controles ISO 27001**: A.8.6 (gestión de capacidad), A.8.15 (registro), A.8.16 (monitoreo)

---

## Contexto

Se pidió evitar que los usuarios saturen el servidor. Se plantearon tres ideas:
guardar los PDFs en Redis, usar una cola tipo Kafka para las descargas y
reescribir partes en Rust. El análisis del código (2026-12-08) mostró:

- **Los PDFs se generan una sola vez**, al emitir, y se guardan en el storage
  (ADR-006). Descargar es leer un archivo de ~9 KB (promedio medido sobre 200
  PDFs): no se vuelve a renderizar.
- **Redis no cachea nada de la verificación**: solo se usa para el rate
  limiting (y como broker de Celery, sin tareas todavía).
- **El cuello de botella real es la emisión por lote**: `issue_batch` genera
  todos los PDFs dentro de la request HTTP. Un lote grande ocupa un proceso de
  gunicorn durante minutos y choca con el `proxy_read_timeout` de 120 s de nginx.
- **Cada verificación pública** hace 2–3 `SELECT` indexados, un `INSERT` en
  `AuditLog` (obligatorio por RNF-25) y, en la verificación por token, un
  `UPDATE` de `scan_count` (RN-12.3).
- El trabajo pesado ya corre en librerías compiladas (`cryptography` es Rust;
  Pillow, psycopg y hashlib son C). Reescribir en Rust no cambia la
  arquitectura y no se adopta.

## Opciones consideradas

### 1. Cola para emitir

- **A — Kafka.** Sirve para flujos de eventos de alto volumen con varios
  consumidores. Requiere su propio clúster, sumado a Redis. Una descarga es una
  request que espera su archivo: no se puede encolar.
  **Veredicto**: ❌ Rechazada. No la pide la arquitectura (ADR-008 define Celery).
- **B — Celery con broker Redis (ADR-008, fase 2).** Celery ya está declarado, al
  igual que `config/celery.py` y el contenedor `worker`, y Redis ya corre.
  **Veredicto**: ✅ Aceptada.

### 2. Qué cachear

- **A — PDFs en Redis.** Duplica los datos del storage, se pierde al reiniciar
  (Redis no tiene volumen en producción) y obliga a invalidar al revocar o
  re-renderizar. La lectura desde disco no es el cuello de botella.
  **Veredicto**: ❌ Rechazada.
- **B — Caché HTTP compartido (nginx/CDN) de `/public/*`.** La request no
  llegaría a Django: se pierde la auditoría (RNF-25) y `scan_count` (RN-12.3).
  **Veredicto**: ❌ Rechazada.
- **C — Caché de datos de verificación en Redis + `ETag` en descargas.** Ahorra
  las lecturas a PostgreSQL y la lectura del archivo, pero conserva la
  auditoría, `scan_count` y el rate limiting en cada request.
  **Veredicto**: ✅ Aceptada.

## Decisión

### Emisión asíncrona por umbral (RN-09.12..RN-09.17)

- `pending` ≤ `ISSUANCE_ASYNC_THRESHOLD` (100): sin cambios, sincrónica (RN-09.7).
- `pending` > umbral: la API pasa la promoción a `issuing`, encola
  `issue_enrollment_batch` con `transaction.on_commit` y responde `202`.
- La tarea procesa **una transacción por fila**, con bloqueo de fila y nueva
  verificación dentro de ella (`pending` y sin `Certificate`). Solo los errores
  de dominio se aíslan por fila; los de infraestructura se propagan para que
  Celery reintente. Un bloqueo en Redis por `enrollment_id` evita dos tareas a la
  vez; `visibility_timeout` se fija explícitamente. La UI detecta un lote
  detenido (2 min sin avance) y ofrece "Reanudar", sin columna nueva: reanudar
  es idempotente. Así el avance es visible en
  `GET /enrollments/{id}` (`counts`), y una caída a mitad no deshace lo ya
  emitido. INV-06 y el bloqueo de fila hacen que repetir la tarea sea seguro.
- **Sin endpoint de tareas ni tabla `IssuanceTask`** (se corrige lo que proponía
  ADR-008): el estado durable ya está en `Enrollment.status` y en los estados de
  `PersonEnrollment`. Si Redis pierde el result backend, no se pierde el progreso.
- Capas (ADR-013): `IssuanceService` decide sincrónico o asíncrono y usa un
  puerto `issuance_queue` del registro. La tarea Celery
  (`apps/infrastructure/celery/tasks.py`) es un adaptador delgado.
  `apps.application` no importa Celery.
- Celery: `acks_late=True`, `autoretry_for` de errores de infraestructura,
  `retry_backoff=True`, `max_retries=3`. `visibility_timeout` del broker mayor
  que la duración esperada de un lote.

### Caché de verificación (RN-11.11..RN-11.14, RN-12.7)

- Puerto `verification_cache` (interfaz en `domain`, adaptador en
  `apps/infrastructure/cache/` sobre el cache de Django, Redis DB 0).
- Clave: `verif:{generación}:{dni|token}:{HMAC-SHA256(clave_derivada, valor)}`,
  con una clave derivada de `SECRET_KEY` (no se usa directamente). El DNI y el
  token no quedan en claro en las claves del caché de verificación (la clave del
  throttle por DNI sí lo contiene: deuda conocida).
- **Invalidación por generación**: `verif:gen` guarda un **valor aleatorio** que
  se reemplaza **después del commit**. No es un contador: si la clave se pierde
  (reinicio o expulsión), se crea otra aleatoria y nunca se resucitan entradas
  viejas. La generación se lee **antes** de consultar PostgreSQL y el resultado se
  guarda bajo esa misma generación (sin carrera con un commit concurrente). La
  invalidación se reintenta 3 veces y, si falla, se registra como `ERROR`. Se
  dispara con cualquier cambio de administrador sobre
  `Certificate`, `CertificateRevocation`, `CertificateType`, `Template`,
  `TemplateVersion`, `Person` o `VerificationToken` (el incremento de
  `scan_count` usa `update()` y no invalida). Las claves viejas expiran por TTL. Los cambios
  de administrador son poco frecuentes frente a las lecturas, por lo que vaciar
  todo es simple y correcto. No se invalida por certificado.
- Los receptores de señales viven en `apps/infrastructure` (la capa que puede
  ver `apps.persistence`). Las escrituras masivas con `QuerySet.update()` no
  disparan señales: los caminos de escritura de esas entidades deben usar
  `save()` o invalidar explícitamente. Los tests lo verifican por
  comportamiento (emitir, revocar, re-renderizar, renombrar).
- Se cachea también el resultado vacío (DNI o token inexistente) con TTL corto
  (5 min), para que ráfagas de enumeración no lleguen a PostgreSQL sin hacer
  crecer la memoria de Redis. Los positivos usan TTL de 1 h: acota el peor caso
  si una invalidación falla. RN-11.5 (tiempo constante) no tiene implementación
  previa: queda como deuda; el caché revela "consultado hace poco", no la
  existencia del DNI.
- Redis es compartido con el broker de Celery: se fija `maxmemory` con política
  `volatile-lru` (solo expulsa claves con TTL, nunca los mensajes de la cola).
- **Siempre por request**: `AuditLog`, throttles, `scan_count` y la evaluación
  de `expires_at`.
- Si Redis falla, se usa PostgreSQL y se registra un `WARNING` (fail-open solo
  para el caché; el rate limiting mantiene su comportamiento actual).

### Descargas (RN-15.6, RN-15.7)

- `ETag: "{pdf_sha256}"`, `Cache-Control: private, no-cache`. `private` permite que el
  navegador guarde el PDF (con datos personales) en su caché local: aceptable,
  igual que cualquier descarga; en equipos compartidos el usuario puede borrarla.
- `If-None-Match` coincidente → `304` sin leer el archivo.
- El PDF se sigue leyendo del storage (ADR-006). Servir desde nginx con
  `X-Accel-Redirect` o un CDN queda pospuesto hasta que una medición lo
  justifique.

## Consecuencias

### Positivas
- Un lote grande ya no ocupa un proceso web ni choca con el timeout de nginx.
- La verificación repetida (mismo DNI o QR) no lee PostgreSQL salvo la
  escritura de auditoría.
- Las descargas repetidas por el mismo navegador no transfieren el PDF.
- Sin servicios nuevos: Redis y Celery ya forman parte del stack.

### Negativas
- El contenedor `worker` pasa a ser **obligatorio** en producción y en
  desarrollo. Sin worker, un lote grande queda en `issuing` hasta que alguien
  lo reanude.
- La emisión asíncrona usa una transacción por fila, no la transacción única de
  RN-09.7. Es aceptable porque la tarea es idempotente (INV-06) y reanudable
  (RN-09.15).
- La invalidación global vacía todo el caché ante cualquier cambio de
  administrador.

### Neutras
- El ahorro del caché es moderado: la escritura en `AuditLog` sigue siendo
  obligatoria en cada request.
- `WEB_CONCURRENCY` de gunicorn debe fijarse en `.env.prod` (no es parte de
  este ADR, pero afecta la capacidad).

## Referencias

- ADR-006 — storage adapter.
- ADR-008 — emisión sincrónica en fase 1, Celery en fase 2 (este ADR activa la fase 2).
- ADR-011 — defensa de endpoints públicos.
- ADR-013 — Clean Architecture.
- ADR-023 — PostgreSQL y velocidad.
- `docs/spec/03-requirements.md` — RF-09, RF-11, RF-12, RF-15, RNF-02.
- `docs/spec/04-performance.md`.
