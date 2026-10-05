# ADR-013 — Clean Architecture y regla de dependencia hacia adentro

**Estado**: Aceptado
**Fecha**: 2026-10-04
**Decisores**: Arquitecto, Dev backend
**Requisitos afectados**: RNF-13 (mantenibilidad), RNF-10 (integridad), RNF-20 (preparación ISO 27001)
**Controles ISO 27001**: A.8.28 (desarrollo seguro)
**Relacionado con**: ADR-001, ADR-002, ADR-003, ADR-006, ADR-007

---

## Contexto

La primera redacción de `AGENTS.md` describía las capas como
`api → application → domain → persistence → infrastructure`, un orden que
refleja el flujo de una request, no la jerarquía de importación. Ese orden
entra en contradicción directa con la regla dura "`apps/domain` no importa
`django`, `models`, ni `psycopg2`": si `domain` estuviera por encima de
`persistence` en un contrato `layers` de import-linter, `domain` podría
importar el ORM.

Además, sin una separación explícita entre entidades puras y modelos ORM:

- `domain` no sería testeable sin Django.
- `application` acabaría importando `django.db.models` por conveniencia.
- La regla de dependencia no sería verificable automáticamente.

Se necesita una fuente de verdad única y ejecutable (no solo documental).

## Opciones consideradas

### Opción A — Mantener el orden literal de `AGENTS.md`
- **Pro**: Cero cambios; el documento ya está escrito.
- **Contra**: Hace imposible cumplir la pureza de `domain`; import-linter
  permitiría imports que la propia spec prohíbe.
- **Veredicto**: ❌ Rechazada.

### Opción B — Clean Architecture estándar (dependencia hacia adentro)
- **Pro**: `domain` es el núcleo puro; `application` orquesta casos de uso;
  `persistence` e `infrastructure` son adaptadores que dependen del núcleo.
  Coincide con la regla dura y con DIP.
- **Contra**: Exige mappers explícitos entre entidades de dominio y modelos
  ORM; algo más de código.
- **Veredicto**: ✅ Aceptada.

### Opción C — Django "apps" monolíticas (models + services juntos)
- **Pro**: Menos carpetas.
- **Contra**: Acopla dominio y ORM; imposible testear dominio sin BD.
- **Veredicto**: ❌ Rechazada.

## Decisión

El orden de capas es **`api → infrastructure → persistence → application → domain`**,
donde `domain` es el núcleo puro y no importa nada externo.

- `domain` contiene entidades puras (dataclasses), interfaces de repositorio
  (ABC/Protocol), `DomainError`, y lógica pura (rendering con ReportLab, QR
  con `qrcode`) sin depender de Django.
- `application` contiene los casos de uso y depende solo de interfaces de
  `domain`. **No** importa `django.db.models` ni `apps.persistence.models`.
- `persistence` es el **único** lugar con ORM de Django. Implementa las
  interfaces definidas en `domain`.
- `api` orquesta: valida la request, llama a `application`, serializa.
- `infrastructure` contiene adaptadores técnicos (storage, rate limiter,
  celery, generación de imagen QR).

Los mappers viven en `persistence/mappers/` y convierten entre entidades de
dominio y modelos Django.

## Consecuencias

### Positivas
- `domain` es testeable sin Django (tests unitarios puros y rápidos).
- `application` es testeable con repositorios in-memory.
- `persistence` se testea contra la BD real (integración).
- La regla de dependencia es ejecutable vía `import-linter` y un test de
  arquitectura, no solo un acuerdo verbal.
- Facilita el cumplimiento de RNF-13 (mantenibilidad) y RNF-20.

### Negativas
- Requiere mappers explícitos entre dominio y persistencia.
- Más paquetes y disciplina de imports.

### Neutras
- La cobertura se reparte por capa; el umbral global (≥85%) no cambia.

## Implementación

### Contratos `import-linter` (`backend/.importlinter`)
```ini
[importlinter]
root_packages = apps

[importlinter:contract:layers]
name = Clean Architecture Layers
type = layers
layers =
    apps.api
    apps.infrastructure
    apps.persistence
    apps.application
    apps.domain

[importlinter:contract:domain-pure]
name = Domain must not depend on Django, DRF, ORM or adapters
type = forbidden
source_modules = apps.domain
forbidden_modules =
    django
    rest_framework
    celery
    apps.persistence
    apps.infrastructure
    apps.api
    apps.application

[importlinter:contract:application-no-django-models]
name = Application must not import Django models directly
type = forbidden
source_modules = apps.application
forbidden_modules =
    apps.persistence.models
    django

[importlinter:contract:domain-no-circular]
name = No circular imports inside domain
type = independence
modules =
    apps.domain
```

### Estructura de carpetas
```
apps/
├── api/                      # Adaptador HTTP
│   ├── serializers/
│   ├── views/
│   ├── throttling.py
│   └── urls.py
├── application/              # Casos de uso
│   ├── excel_ingestion/
│   ├── template_version/
│   ├── issuance/
│   ├── verification/
│   └── audit/
├── domain/                   # Núcleo puro (SIN Django)
│   ├── entities/             # dataclasses puras
│   ├── repositories/         # interfaces (ABC/Protocol)
│   ├── exceptions.py         # DomainError
│   ├── rendering/            # ReportLab puro (no importa Django)
│   └── qr/                   # qrcode puro
├── persistence/              # Adaptador ORM (ÚNICO con Django models)
│   ├── models/
│   ├── repositories/
│   ├── mappers/
│   └── migrations/
└── infrastructure/           # Adaptadores técnicos
    ├── storage/
    ├── rate_limiter/
    ├── celery/
    └── qr_image/
```

### Puertos, registry y UnitOfWork
- Los servicios de `application` dependen de **puertos** (`typing.Protocol`)
  definidos en `apps/domain/repositories/`: `PersonRepository`,
  `CertificateRepository`, `VerificationTokenRepository`,
  `PersonEnrollmentRepository` y `UnitOfWork`.
- Las implementaciones Django viven en `apps/persistence/repositories/` y se
  registran en `apps/application/registry.py` desde
  `PersistenceConfig.ready()`. Así `IssuanceService()` puede construirse sin
  argumentos sin que `application` importe Django.
- La atomicidad se expone como puerto `UnitOfWork.atomic()` (implementado con
  `django.db.transaction.atomic()`), de modo que `application` no importa
  `django` para gestionar transacciones.
- Nota: el contrato `application-no-django-models` prohíbe `django` (no solo
  `django.db.models`) porque import-linter no admite subpaquetes de paquetes
  externos dentro de `forbidden_modules`.

### Verificación en la suite
`backend/tests/architecture/test_layers.py` ejecuta `lint-imports` como un
test más (marker `architecture`), de modo que una violación rompa la suite.

## Referencias
- `AGENTS.md` — sección "Arquitectura".
- `backend/.importlinter` — contratos de capas.
- `backend/tests/architecture/test_layers.py`.
- `docs/spec/03-requirements.md` — RNF-13, RNF-20.
- Robert C. Martin, *Clean Architecture* (regla de dependencia).
- Alistair Cockburn, *Hexagonal Architecture* (ports & adapters).
