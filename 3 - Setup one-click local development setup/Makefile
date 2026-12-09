COMPOSE ?= docker compose

.PHONY: help setup doctor db build migrate run smoke ps logs down

help:
	@printf 'First run: make run (creates .env, starts DB, builds image, migrates, starts API)\n'
	@printf 'Individual targets: setup doctor db build migrate run smoke ps logs down\n'

setup:
	@if [ ! -f .env ]; then cp .env.example .env; printf 'Created .env from .env.example; review local credentials if needed.\n'; fi

doctor:
	@command -v docker >/dev/null || { printf 'Docker is missing. Run: bash scripts/install_tools.sh\n' >&2; exit 1; }
	@docker compose version >/dev/null || { printf 'Docker Compose is missing. Run: bash scripts/install_tools.sh\n' >&2; exit 1; }
	@docker info >/dev/null 2>&1 || { printf 'Docker Engine is unavailable. Start Docker Desktop or the Docker service.\n' >&2; exit 1; }
	@command -v curl >/dev/null || { printf 'curl is missing. Run: bash scripts/install_tools.sh\n' >&2; exit 1; }

db: setup doctor
	$(COMPOSE) up -d --wait db

build: setup doctor
	$(COMPOSE) build api

migrate: setup doctor
	$(COMPOSE) up -d --wait db
	$(COMPOSE) build api
	$(COMPOSE) run --rm --no-deps migrate

run: setup doctor
	$(COMPOSE) up -d --wait db
	$(COMPOSE) build api
	$(COMPOSE) run --rm --no-deps migrate
	$(COMPOSE) up -d --no-build --no-deps --wait api

smoke:
	@set -eu; address=$$($(COMPOSE) port api 8000); \
		curl --fail --silent --show-error "http://$$address/healthcheck"; printf '\n'; \
		curl --fail --silent --show-error "http://$$address/api/v1/students"; printf '\n'

ps:
	$(COMPOSE) ps -a

logs:
	$(COMPOSE) logs --follow api db

down:
	$(COMPOSE) down
