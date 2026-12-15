---
name: refactoring-code
description: Reestructuración segura del código existente. Usalo al mejorar código que ya funciona, sin cambiar su comportamiento.
---

# Refactoring seguro

Refactorizar cambia la estructura, no el comportamiento. Si cambia el comportamiento, es otra tarea (con su spec y su prueba).

## Antes de tocar nada

1. Confirma que la suite relevante está **en verde**. Un refactor sobre pruebas rojas no se puede verificar.
2. Si el área no tiene pruebas, añade primero pruebas de caracterización que fijen el comportamiento actual.
3. Confirma que el cambio respeta la arquitectura: `lint-imports` debe seguir en verde (`apps.domain` no importa Django ni capas externas).

## Pasos

1. Cambios pequeños, uno por commit o por paso.
2. Ejecuta las pruebas tras cada paso.
3. Renombra y mueve con herramientas, no a mano, cuando sea posible.
4. Mantén el estilo del archivo vecino (nombres, comentarios, idiomas: código en inglés, mensajes en español).

## Qué buscar

- Duplicación entre servicios de `apps/application/` o entre vistas de `apps/api/views/`.
- Lógica de negocio dentro de una vista o de un serializer: debe moverse a application o domain.
- Modelos de Django usados fuera de `apps/persistence/`: viola ADR-013.
- Componentes React con demasiadas responsabilidades: separa lógica de datos (`lib/api/hooks`) de presentación.

## Verificación final

- Backend: `make lint`, `make lint-imports`, `make test`.
- Frontend: `make fe-lint`, `make fe-typecheck`, `make fe-test`.
- Si el refactor toca contratos, `make api-diff` debe seguir sin errores `ERR`.
- Actualiza la documentación de la wiki (`docs/wiki/`) si cambió la estructura descrita.
