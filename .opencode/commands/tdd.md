---
description: Ejecutar un ciclo TDD completo para una tarea
---

Vas a ejecutar UN ciclo TDD completo. Sigue este procedimiento estrictamente:

1. **Identificar la tarea**: lee `docs/spec/02-use-cases.md` y `docs/spec/03-requirements.md`
   para encontrar los RF/RNF/INV que aún no tienen test verde.

2. **Escribir el test rojo**:
   - Un test por comportamiento.
   - Marcarlo con `@pytest.mark.rf("RF-XX")` y `@pytest.mark.inv("INV-XX")` cuando aplique.
   - Nombre: `test_<action>_<condition>_<expected>`.
   - Ejecutarlo. DEBE FALLAR. Si pasa, el test no sirve.

3. **Implementación mínima**:
   - Escribe el código más simple que pase el test.
   - Sin optimizaciones prematuras.
   - Sin abstracciones que no se usen aún.

4. **Verde**:
   - Ejecuta el test. DEBE PASAR.
   - Ejecuta la suite completa. No debe romper nada.

5. **Refactor**:
   - Extrae funciones, elimina duplicación, aplica SOLID.
   - Los tests deben seguir verdes.

6. **Verificar trazabilidad**:
   - `python scripts/verify_traceability.py` debe pasar.
   - `import-linter` debe pasar.

7. **Commit**:
   - `feat(<scope>): <descripción>` o `test(<scope>): ...`
   - Un commit por ciclo.

Al terminar, reporta: archivos tocados, tests añadidos, tests verdes/rojos.