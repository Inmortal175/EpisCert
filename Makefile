COMPOSE := docker compose -f docker-compose.dev.yml
BACKEND := $(COMPOSE) run --rm backend
FRONTEND := $(COMPOSE) run --rm frontend

# --- Producción (todo en contenedores; ver docs/deploy/produccion.md) ---
ENV_PROD ?= .env.prod
PROD_COMPOSE := docker compose --env-file $(ENV_PROD) -f docker-compose.prod.yml
EDGE_NETWORK = $(shell grep -E '^EDGE_NETWORK=' $(ENV_PROD) 2>/dev/null | cut -d= -f2-)
# oasdiff es sensible a cambios de formato: se fija la versión para evitar
# diferencias espurias (T-094). El schema runtime antepone `/api/v1` a los
# paths; el contrato oficial no, por eso se recorta con --strip-prefix-revision.
OASDIFF_VERSION := v1.11.7

.PHONY: help up down build restart logs ps test test-unit test-integration \
        migrate makemigrations shell dbshell lint fmt cov lint-imports verify clean \
        schema-validate api-export api-diff \
        fe-lock fe-install fe-dev fe-restart fe-shell fe-build fe-test fe-test-coverage \
        fe-e2e fe-e2e-install fe-lint fe-typecheck fe-types fe-types-check fe-clean \
        e2e-db-reset test-sqlite d1-probe test-d1-engine d1-flows cf-deploy

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Levanta postgres, redis, backend, worker (emisión en segundo plano) y mailhog
	$(COMPOSE) up -d postgres redis backend worker mailhog

down: ## Baja el stack (conserva volúmenes)
	$(COMPOSE) down

build: ## Construye las imágenes
	$(COMPOSE) build

restart: ## Reinicia el backend
	$(COMPOSE) restart backend

logs: ## Sigue los logs del stack
	$(COMPOSE) logs -f

ps: ## Estado de los contenedores
	$(COMPOSE) ps

test: ## Corre toda la suite de tests
	$(BACKEND) pytest

test-sqlite: ## Corre la suite sobre SQLite, el motor de Cloudflare D1
	$(BACKEND) pytest --ds=config.settings.test_sqlite

test-d1-engine: ## Corre la suite sobre el motor de D1 (base SQLite nueva por prueba)
	$(COMPOSE) run --rm -e D1_SUITE=1 backend pytest --ds=config.settings.test_sqlite -n 4

D1_GATEWAY := $(COMPOSE) -f deploy/cloudflare/d1-gateway/compose.yml

d1-flows: ## Recorre los casos de uso contra el D1 local de Wrangler (sin cuenta)
	$(D1_GATEWAY) up -d --build --wait d1
	$(D1_GATEWAY) run --rm --no-deps -e D1_GATEWAY_URL=http://d1:8787 -e MEDIA_ROOT=/tmp/media \
	  backend python -m tests.d1_flows /tmp/flows.sqlite3; \
	  status=$$?; $(D1_GATEWAY) rm -sf d1; exit $$status

CF := $(COMPOSE) -f deploy/cloudflare/compose.yml

cf-deploy: ## Despliega backend, frontend, cola y base en Cloudflare (necesita .env.cloudflare)
	$(CF) run --rm --build cf sh deploy/cloudflare/secrets.sh
	$(COMPOSE) run --rm --no-deps -v "$(CURDIR)/deploy/cloudflare/out:/out" backend \
	  sh -c '. /out/secrets.env && ADMIN_PASSWORD=$$ADMIN_PASSWORD python scripts/export_d1_schema.py /out/schema.sql'
	$(CF) run --rm cf sh deploy/cloudflare/deploy.sh

D1_PROBE := deploy/cloudflare-spike/d1-probe

d1-probe: ## Sonda de RNF-47 contra el D1 local de Wrangler (T-292, sin cuenta)
	$(COMPOSE) run --rm --no-deps -v "$(CURDIR)/$(D1_PROBE):/probe" backend python /probe/dump_sqlite.py /probe/out/dump.json
	docker compose -f $(D1_PROBE)/compose.yml run --rm --build runner; \
	  status=$$?; docker compose -f $(D1_PROBE)/compose.yml down; exit $$status

test-unit: ## Corre solo tests unitarios
	$(BACKEND) pytest tests/unit

test-integration: ## Corre solo tests de integración
	$(BACKEND) pytest tests/integration

migrate: ## Aplica migraciones
	$(BACKEND) python manage.py migrate

makemigrations: ## Crea migraciones
	$(BACKEND) python manage.py makemigrations

shell: ## Shell de Django
	$(BACKEND) python manage.py shell

dbshell: ## Shell de PostgreSQL
	$(COMPOSE) exec postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)

lint: ## Verifica estilo con ruff
	$(BACKEND) ruff check .

fmt: ## Formatea con ruff
	$(BACKEND) ruff format .

cov: ## Cobertura de tests
	$(BACKEND) pytest --cov=apps --cov-report=term-missing

lint-imports: ## Verifica reglas de arquitectura
	$(BACKEND) lint-imports

schema-validate: ## Valida el schema OpenAPI con drf-spectacular
	$(BACKEND) python manage.py spectacular --validate --fail-on-warn

api-export: ## Exporta el schema runtime a openapi.generated.yaml (no oficial)
	$(BACKEND) python manage.py spectacular --file docs/api/openapi.generated.yaml --validate

api-diff: ## Detecta cambios peligrosos del contrato (oficial vs runtime)
	# El subcomando `diff` no soporta --fail-on; `breaking` sí. El schema
	# runtime antepone /api/v1 a los paths, por eso --strip-prefix-revision.
	docker run --rm -v "$(CURDIR):/work" -w /work tufin/oasdiff:$(OASDIFF_VERSION) breaking docs/api/openapi.yaml docs/api/openapi.generated.yaml --strip-prefix-revision /api/v1 --fail-on ERR

verify: ## Verifica trazabilidad RF/RNF/INV
	$(BACKEND) python scripts/verify_traceability.py

clean: ## Baja el stack y borra volúmenes
	$(COMPOSE) down -v

# --- Frontend (Next.js) ---

fe-lock: ## Genera frontend/package-lock.json sin instalar (bootstrap)
	docker run --rm -v "$(CURDIR)/frontend:/app" -w /app node:22-bookworm-slim npm install --package-lock-only

fe-install: ## Instala dependencias del frontend en el contenedor
	$(FRONTEND) npm install

fe-dev: ## Levanta backend + frontend (http://localhost:3000)
	$(COMPOSE) up -d --build frontend

fe-restart: ## Reinicia el frontend (recarga el manifiesto de rutas de Next)
	$(COMPOSE) restart frontend

fe-shell: ## Shell bash dentro del contenedor frontend
	$(COMPOSE) run --rm frontend bash

fe-build: ## Build de producción del frontend
	$(FRONTEND) npm run build

fe-test: ## Tests unitarios del frontend (vitest)
	$(FRONTEND) npm run test

fe-test-coverage: ## Cobertura de tests del frontend
	$(FRONTEND) npm run test:coverage

fe-e2e: e2e-db-reset ## Tests E2E del frontend (Playwright)
	$(FRONTEND) npm run test:e2e

e2e-db-reset: ## Resetea los datos para E2E (flush) y re-siembra el admin
	$(BACKEND) python manage.py flush --no-input
	$(BACKEND) python manage.py shell -c "from django.contrib.auth import get_user_model; U = get_user_model(); U.objects.filter(username='admin').exists() or U.objects.create_superuser('admin', 'admin@example.com', 'admin123')"

fe-e2e-install: ## Instala Chromium + deps del sistema para Playwright (una vez)
	$(FRONTEND) npx playwright install --with-deps chromium

fe-lint: ## Lint del frontend (eslint)
	$(FRONTEND) npm run lint

fe-typecheck: ## Type-check del frontend (tsc --noEmit)
	$(FRONTEND) npm run type-check

fe-types: ## Genera frontend/lib/types.d.ts desde openapi.yaml
	$(FRONTEND) npm run generate:types

fe-types-check: ## Verifica que no haya drift en types.d.ts
	$(FRONTEND) npm run check:types

fe-clean: ## Borra node_modules y .next del frontend
	$(FRONTEND) sh -c "rm -rf node_modules .next"

# --- Producción ---

.PHONY: prod-network prod-build prod-migrate prod-deploy prod-up prod-down prod-logs prod-ps

prod-network: ## Crea la red EDGE_NETWORK (compartida con el nginx público) si no existe
	@test -n "$(EDGE_NETWORK)" || (echo "EDGE_NETWORK no está definido en $(ENV_PROD)" && exit 1)
	docker network inspect "$(EDGE_NETWORK)" >/dev/null 2>&1 || docker network create "$(EDGE_NETWORK)"

prod-build: ## Construye las imágenes de producción
	$(PROD_COMPOSE) build

prod-migrate: ## Aplica migraciones de producción (contenedor efímero)
	$(PROD_COMPOSE) run --rm migrate

prod-deploy: prod-network prod-build prod-migrate ## Despliegue completo: red, build, migraciones y arranque
	$(PROD_COMPOSE) up -d postgres redis backend worker frontend nginx

prod-up: prod-network ## Arranca el stack sin reconstruir ni migrar
	$(PROD_COMPOSE) up -d postgres redis backend worker frontend nginx

prod-down: ## Baja el stack de producción (conserva volúmenes)
	$(PROD_COMPOSE) down

prod-logs: ## Sigue los logs de producción
	$(PROD_COMPOSE) logs -f

prod-ps: ## Estado de los contenedores de producción
	$(PROD_COMPOSE) ps

# --- Pruebas de carga (k6 en Docker; usar contra STAGING) ---
.PHONY: load-test
load-test: ## k6: make load-test BASE_URL=https://staging... PROFILE=smoke|load|peak [TOKEN=.. DNIS=a,b LOAD_TEST_KEY=..]
	docker run --rm -i -v "$(CURDIR)/load:/load:ro" \
	  -e BASE_URL -e PROFILE -e TOKEN -e DNIS -e LOAD_TEST_KEY \
	  grafana/k6:latest run /load/verify.js
