---
title: "README, AGENTS.md e IMPROVEMENTS.md"
type: fuente
tags: [readme, convenciones, metodologia, mejoras]
source: ["README.md", "AGENTS.md", "IMPROVEMENTS.md"]
---

# README, AGENTS.md e IMPROVEMENTS.md

## README.md

Descripción corta del sistema (single-tenant, un solo rol Administrador,
verificación pública anónima), stack, arquitectura, cómo levantar el entorno con
`make up` y `make fe-dev`, cómo testear, estructura de carpetas y el resumen del
contrato de API. Las URL de desarrollo son `http://localhost:8000` (API y Swagger en
`/api/v1/docs/`) y `http://localhost:3000` (frontend). Ver [[sintesis/configuracion-y-operacion]].

Incluye una sección de solución de problemas: rutas nuevas de Next que dan 500 hasta
reiniciar el frontend (`make fe-restart`) y `ECONNREFUSED :8000` mientras el backend
arranca.

## AGENTS.md

Reglas del proyecto para cualquier colaborador o agente:

- **Idioma**: código en inglés; UI, errores de dominio y docs en español latinoamericano. Ver [[conceptos/convenciones-de-idioma]].
- **Metodología**: SDD + TDD. Sin código de producción sin spec en `docs/spec/`, test rojo, implementación mínima y refactor. Ver [[conceptos/sdd-tdd-y-trazabilidad]].
- **Arquitectura**: Clean Architecture con `lint-imports` en CI. Ver [[conceptos/arquitectura-en-capas]].
- **Tests**: `pytest` + `pytest-django` + `factory_boy` + `hypothesis`; cobertura mínima 85%; markers `rf`, `rnf`, `inv`.
- **Errores**: RFC 7807 (`application/problem+json`), nunca stack traces al cliente. Ver [[conceptos/errores-rfc-7807]].
- **Commits**: Conventional Commits; un commit por ciclo TDD completo.
- **Prohibido**: `print()` para debug, secretos hardcodeados, `except Exception:` sin log, `# type: ignore` sin justificación, código sin test, mockear la base de datos en pruebas de integración.
- **Ejecución**: todo corre en Docker. El host solo tiene Docker y Git. Los comandos se ejecutan a través de los targets del Makefile.

## IMPROVEMENTS.md

Registro de mejoras de la funcionalidad de **tipos de certificado**: código
autogenerado (ADR-019), creación de campos al crear el tipo, breadcrumbs en todas
las páginas, componente mejorado, validación actualizada, nuevas traducciones
(es-PE) y una lista de mejoras opcionales futuras. Ver [[entidades/certificate-type]] y [[entidades/certificate-type-sequence]].

## Relacionado
- [[sintesis/vision-general]]
- [[fuentes/registro-iteraciones]]
