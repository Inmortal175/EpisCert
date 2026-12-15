---
name: optimizing-code
description: Optimización del rendimiento. Usalo cuando el código es lento o hay cuellos de botella medidos (consultas, emisión de lotes, render de PDF, renderizado en UI).
---

# Optimización guiada por medición

No optimices sin medir. Cada optimización necesita una métrica antes y después, y una prueba que proteja el comportamiento.

## Pasos

1. **Define la meta.** Usa las metas de `docs/spec/04-performance.md` y RNF-01 (emisión), RNF-02 (verificación).
2. **Mide.** Tiempo de la operación completa y, dentro de ella, dónde se va el tiempo (perfil o logs con `logging`).
3. **Localiza el cuello de botella.** Suele estar en una de estas zonas:
   - Consultas N+1 en listados → usa `select_related` / `prefetch_related`.
   - Lotes de emisión → render y escritura de PDF por persona; revisa paralelismo y tamaño del lote.
   - Carga de Excel → parseo fila a fila; agrupa escrituras con `bulk_create`.
   - Frontend → renders innecesarios, listas sin paginar (RNF-44 fija 10 filas en admin, 5 en búsqueda pública).
4. **Cambia una cosa.** Mide de nuevo.
5. **Protege.** Añade una prueba de comportamiento (la optimización no debe cambiar el resultado) y, si aplica, una prueba de carga en `tests/integration/` marcada `slow`.
6. **Registra** el antes y el después en `docs/traceability/iterations.md`.

## Reglas del proyecto que no se negocian al optimizar

- El render debe seguir siendo determinista (RNF-03): una optimización no puede cambiar `pdf_sha256` para el mismo snapshot.
- Las consultas públicas no deben filtrar campos nuevos por accidente al aligerarlas (RNF-06).
- Caché de throttling: no cambies el backend de caché sin revisar el rate limit (RF-20).

## Qué evitar

- Caché sin invalidación clara.
- Índices añadidos sin medir el costo de escritura.
- Micro-optimizaciones en código que no está en el camino crítico.
