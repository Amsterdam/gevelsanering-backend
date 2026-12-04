.PHONY: manifests deploy

dc = docker compose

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

migrate:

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

dev:
	nohup kubycat kubycat-config.yaml > /dev/null 2>&1&

.env: .env.template                  ## Create .env file from the template
	@if [ -f ".env" ]; then \
		echo "Destination file .env already exists. Skipping"; \
	else \
		echo "Copying .env.template >>> .env"; \
		cp --backup --suffix=".backup" ".env.template" ".env"; \
	fi
