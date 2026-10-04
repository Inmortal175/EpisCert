---
description: Leer el estado del proyecto y proponer el siguiente paso
---

Lee, en este orden:
1. `AGENTS.md`
2. `docs/spec/00-glossary.md`
3. `docs/spec/01-invariants.md`
4. `docs/spec/02-use-cases.md`
5. `docs/spec/03-requirements.md`
6. `docs/adr/` (todos los ADRs)
7. `tests/integration/test_invariants.py`
8. `tests/api/test_security.py`

Luego:
1. Ejecuta `pytest --collect-only -q` para ver qué tests existen.
2. Ejecuta `pytest -q` para ver cuáles pasan y cuáles fallan.
3. Lista los tests rojos agrupados por US.
4. Propón la **siguiente tarea TDD** (una sola), indicando:
   - US/RF/INV que aborda.
   - Tests que hay que poner verdes.
   - Archivos que hay que crear/modificar.
   - Dependencias (migraciones, apps Django, etc.).
5. Espera mi confirmación antes de tocar código.