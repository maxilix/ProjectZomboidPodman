# PZP developer entry points.
# Linters and tests run inside the dev tools image (tests/Containerfile.dev),
# so the host only needs podman and make.

PODMAN    ?= podman
DEV_IMAGE ?= localhost/pzp-dev:latest
IMAGE     ?= localhost/pzp:latest

# The repository is mounted read-only: tools must never write into it.
# SELinux separation is disabled for this container only, instead of
# relabelling the whole source tree with :Z.
DEV_RUN = $(PODMAN) run --rm --security-opt label=disable \
	--volume "$(CURDIR):/src:ro" $(DEV_IMAGE)

.DEFAULT_GOAL := help
.PHONY: help image dev-image lint test

help:
	@echo "make image       build the server image"
	@echo "make dev-image   build the dev tools image"
	@echo "make lint        run shellcheck, ruff and mypy"
	@echo "make test        run bats and pytest unit tests"

image:
	$(PODMAN) build --tag $(IMAGE) --file Containerfile .

dev-image:
	$(PODMAN) build --quiet --tag $(DEV_IMAGE) --file tests/Containerfile.dev tests

lint: dev-image
	$(DEV_RUN) tests/lint.sh

test: dev-image
	$(DEV_RUN) tests/run-tests.sh
