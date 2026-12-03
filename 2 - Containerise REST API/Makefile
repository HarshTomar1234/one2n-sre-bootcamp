DOCKER ?= docker
REPO_ROOT := $(shell cd .. && pwd -P)
VERSION ?= 1.2.0
IMAGE_NAME ?= one2n-student-api
IMAGE := $(IMAGE_NAME):$(VERSION)
CONTAINER_NAME ?= one2n-student-api
VOLUME_NAME ?= one2n-student-data
PORT ?= 8000
LOG_LEVEL ?= INFO
DATABASE_URL ?= sqlite:////app/instance/students.db
PYTHON ?= python3
HOST_DB ?= $(REPO_ROOT)/1 - Create a simple REST API Webserver/instance/students.db
API_URL ?= http://127.0.0.1:$(PORT)

.PHONY: help check-version build run smoke preview-host-data import-host-data logs stop size

help:
	@printf 'Targets: build, run, smoke, preview-host-data, import-host-data, logs, stop, size\n'
	@printf 'Overrides: VERSION=1.2.0 PORT=8000 LOG_LEVEL=INFO DATABASE_URL=...\n'

check-version:
	@printf '%s\n' '$(VERSION)' | grep -Eq '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$$' || { printf 'VERSION must be MAJOR.MINOR.PATCH without leading zeros, for example 1.2.0\n' >&2; exit 1; }

build: check-version
	$(DOCKER) build --file "$(CURDIR)/Dockerfile" --build-arg "APP_VERSION=$(VERSION)" --tag "$(IMAGE)" "$(REPO_ROOT)"

run: check-version
	$(DOCKER) run --detach --name "$(CONTAINER_NAME)" --publish "127.0.0.1:$(PORT):8000" --mount "type=volume,source=$(VOLUME_NAME),target=/app/instance" --env "DATABASE_URL=$(DATABASE_URL)" --env "LOG_LEVEL=$(LOG_LEVEL)" "$(IMAGE)"

smoke:
	@attempt=0; while [ "$$attempt" -lt 20 ]; do \
		if curl --fail --silent "http://127.0.0.1:$(PORT)/healthcheck" >/dev/null; then \
			curl --fail --silent --show-error "http://127.0.0.1:$(PORT)/healthcheck"; printf '\n'; \
			curl --fail --silent --show-error "http://127.0.0.1:$(PORT)/api/v1/students"; printf '\n'; \
			exit 0; \
		fi; \
		attempt=$$((attempt + 1)); sleep 1; \
	done; \
	$(DOCKER) logs "$(CONTAINER_NAME)"; exit 1

preview-host-data:
	$(PYTHON) import_host_data.py --db "$(HOST_DB)" --url "$(API_URL)" --dry-run

import-host-data:
	$(PYTHON) import_host_data.py --db "$(HOST_DB)" --url "$(API_URL)"

logs:
	$(DOCKER) logs --follow "$(CONTAINER_NAME)"

stop:
	$(DOCKER) rm --force "$(CONTAINER_NAME)"

size: check-version
	$(DOCKER) image ls "$(IMAGE)"
