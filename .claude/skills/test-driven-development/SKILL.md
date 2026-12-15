---
name: test-driven-development
description: Ciclo TDD Red-Green-Refactor. Usalo al iniciar funciones nuevas o al corregir errores, antes de escribir código de producción.
---

# Test-Driven Development (Red → Green → Refactor)

Aplica el ciclo de `AGENTS.md`: spec → test rojo → implementación mínima → refactor. Nunca al revés.

## Pasos

1. **Spec primero.** Confirma que el requisito (RF/RNF/INV) existe en `docs/spec/`. Si no existe, añádelo antes de seguir.
2. **Red.** Escribe una prueba que describa el comportamiento. Ejecútala y verifica que falla **por la razón correcta** (aserción de negocio, no error de importación ni de sintaxis).
3. **Green.** Escribe la mínima implementación que hace pasar la prueba. Nada especulativo.
4. **Refactor.** Limpia manteniendo las pruebas en verde.
5. **Trazabilidad.** Añade la fila en `docs/traceability/matrix.md` y el marcador `@pytest.mark.rf/rnf/inv("ID")`. Corre `make verify`.

## Convenciones del proyecto

- Nombres de prueba: `test_<action>_<condition>_<expected>`.
- Backend: `backend/tests/` con `pytest`, `pytest-django`, `factory_boy`. Integración sin mocks de base de datos.
- Frontend: `frontend/tests/unit/` con Vitest.
- Un commit por ciclo completo (spec + prueba + implementación). Nunca con pruebas en rojo, salvo el commit inicial de pruebas.

## Ejecución (solo Docker)

- Backend: `docker compose -f docker-compose.dev.yml run --rm backend pytest <ruta>` (equivalente a `make test-unit`).
- Frontend: `docker compose -f docker-compose.dev.yml run --rm frontend npm run test -- <ruta>`.

## Señales de alarma

- Prueba que pasa en el primer intento: probablemente no prueba nada nuevo.
- Implementación escrita antes que la prueba.
- Prueba que falla por `ImportError` o `NameError`: eso es un rojo inválido, corrígelo primero.
