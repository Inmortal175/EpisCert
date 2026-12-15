---
name: debugging
description: Resolución sistemática de problemas. Usalo ante errores, fallas en pruebas o comportamientos inesperados, antes de proponer un cambio.
---

# Debugging sistemático

No cambies código hasta entender la causa. Sigue estos pasos en orden.

## Pasos

1. **Reproduce.** Obtén un caso mínimo que falle de forma consistente. Si es una prueba, ejecútala sola.
2. **Lee el error completo.** Stack trace, código HTTP, `code` de `DomainError` y mensaje. Los errores de API siguen RFC 7807 (`application/problem+json`).
3. **Forma una hipótesis** y di qué observación la refutaría.
4. **Verifica la hipótesis** con el menor cambio posible: un log con `logging` (nunca `print()`), una consulta, o una prueba que aísle el caso.
5. **Corrige la causa**, no el síntoma. Si el fallo es de una prueba, decide primero si la prueba o el código están mal, con la spec como árbitro.
6. **Añade una prueba de regresión** que falle sin el arreglo.
7. **Registra** el hallazgo en `docs/traceability/iterations.md` si el error era de comportamiento y no de tipeo.

## Particularidades de este proyecto

- **Frontend:** tras cambios en UI, reinicia con `make fe-restart` (o `docker compose restart frontend`) y recarga con Ctrl+F5. Un 500 solo en una ruta nueva suele ser caché del manifiesto de Next.
- **Backend sin conexión:** `ECONNREFUSED :8000` en el frontend significa que el backend está reiniciando.
- **Base de datos:** si un test de integración falla por datos residuales, revisa que las pruebas no compartan estado. No mockees la base en integración.
- **Ejecución:** no instales dependencias ni ejecutes Python/Node en el host. Todo va por Docker.

## Antipatrones

- Probar cambios al azar sin hipótesis.
- Silenciar una excepción con `except Exception:` sin log.
- Añadir `# type: ignore` sin justificación.
