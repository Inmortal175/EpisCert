# Steering: Convenciones

- Idioma: código en inglés, UI/docs en español latinoamericano.
- SDD+TDD: spec → test rojo → impl mínima → verde → refactor.
- Clean Architecture con capas verificadas por import-linter.
- Errores: RFC 7807.
- Cobertura mínima: 85%.
- Un commit por ciclo TDD.

Al generar tareas, respeta el orden de dependencia:
1. Modelos Django + migraciones (INV-03, INV-04, INV-05, INV-09).
2. Métodos de dominio (publish, resolver).
3. Servicios de aplicación (ExcelIngestion, SnapshotBuilder, IssuanceService).
4. API endpoints.
5. Frontend.