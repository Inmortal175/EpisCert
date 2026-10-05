COMPOSE := docker compose -f docker-compose.dev.yml
BACKEND := $(COMPOSE) run --rm backend

.PHONY: help up down build restart logs ps test test-unit test-integration \
        migrate makemigrations shell dbshell lint fmt cov lint-imports verify clean

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Levanta postgres, redis, backend y mailhog
	$(COMPOSE) up -d postgres redis backend mailhog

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

verify: ## Verifica trazabilidad RF/RNF/INV
	$(BACKEND) python scripts/verify_traceability.py

clean: ## Baja el stack y borra volúmenes
	$(COMPOSE) down -v
