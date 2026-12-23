.PHONY: manifests deploy

UID:=$(shell id --user)
GID:=$(shell id --group)

dc = docker compose
run = $(dc) -f docker-compose.local.yml run --rm -u ${UID}:${GID} --entrypoint=""
manage = $(run) gevelsanering-backend python manage.py

ENVIRONMENT ?= local
HELM_ARGS = manifests/chart \
	-f manifests/values.yaml \
	-f manifests/env/${ENVIRONMENT}.yaml \
	--set image.tag=${VERSION}

REGISTRY ?= 127.0.0.1:5001
REPOSITORY ?= ams-woon/gevelsanering/backend
VERSION ?= latest

build: .env
	$(dc) build

test: .env
	echo "No tests available"

migrations:                         ## Make migrations
	$(manage) makemigrations $(ARGS)

migrate:                            ## Migrate
	$(manage) migrate

push:
	$(dc) push


manifests:
	@helm template wonen $(HELM_ARGS) $(ARGS)

deploy: manifests
	helm upgrade --install wonen $(HELM_ARGS) $(ARGS)

update-chart:
	rm -rf manifests/chart
	git clone --branch 1.5.2 --depth 1 git@github.com:Amsterdam/helm-application.git manifests/chart
	rm -rf manifests/chart/.git

clean:
	$(dc) down -v --remove-orphans

reset:
	helm uninstall wonen

refresh: reset build push deploy

dev:                                ## Run the development app
	$(dc) -f docker-compose.local.yml up

bash:                               ## Run the container and start bash
	$(run) gevelsanering-backend bash

.env: .env.template                  ## Create .env file from the template
	@if [ -f ".env" ]; then \
		echo "Destination file .env already exists. Skipping"; \
	else \
		echo "Copying .env.template >>> .env"; \
		cp --backup --suffix=".backup" ".env.template" ".env"; \
	fi

dummy:                           ## Load $fixtures
	$(manage) loaddata dummy
