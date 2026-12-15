---
name: dependency-management
description: Administración de paquetes y versiones. Usalo al actualizar, agregar o auditar dependencias de Python (backend) o Node (frontend).
---

# Gestión de dependencias

Regla central de `AGENTS.md`: **nada de `pip install`, `npm install` ni `npx` en el host**. Las dependencias se cambian dentro de los contenedores y el lockfile se commitea.

## Backend (Python)

- Dependencias declaradas en `backend/pyproject.toml`. Usa versiones acotadas (`>=x,<y` cuando la API cambia entre mayores).
- Para agregar una dependencia: edita `pyproject.toml`, reconstruye la imagen (`make build`) y corre `make test`.
- Revisa licencia y mantenimiento antes de agregar. Prefiere librerías ya usadas (por ejemplo `uuid-utils` para UUID v7, ADR-018).

## Frontend (Node)

- `frontend/package.json` y `frontend/package-lock.json`. El lockfile siempre va en el commit.
- Agregar: `docker compose -f docker-compose.dev.yml run --rm frontend npm install <pkg>` (el `make fe-lock` y `make fe-install` existen para regenerar).
- Tras cambios de tipos de API, `make fe-types-check` debe estar en verde.

## Auditoría

- Backend: revisa CVEs con la herramienta de auditoría dentro del contenedor (`pip-audit` si se agrega como dev dependency). Documenta la decisión en `docs/adr/` si una vulnerabilidad se acepta.
- Frontend: `npm audit` dentro del contenedor. Las vulnerabilidades críticas bloquean el merge.

## Actualización

1. Actualiza una dependencia a la vez.
2. Lee el changelog y busca cambios rompientes.
3. Corre `make test`, `make fe-test`, `make fe-e2e` y `make lint-imports`.
4. Si cambió una API pública del backend, corre `make api-diff`.
5. Registra la actualización en `docs/traceability/iterations.md`.

## Prohibido

- Dependencias sin versión fijada en el lockfile.
- Instalar paquetes directo en el host para "probar algo".
- Copiar código de una librería al proyecto para evitar una dependencia sin decisión registrada.
