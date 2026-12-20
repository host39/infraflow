# Infraflow: everything runs from the deployer. Private files live in
# INFRAFLOW_HOME, outside this repository (docs/SECRETS.md).
INFRAFLOW_HOME ?= $(HOME)/.config/infraflow
export INFRAFLOW_HOME
export SOPS_AGE_KEY_FILE ?= $(INFRAFLOW_HOME)/age.key
export PATH := $(CURDIR)/.cache/bin:$(PATH)

.PHONY: help setup secrets deploy check lint leaks images diagram diagram-check test

help: ## Show the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install Ansible, linters and the pinned tools on the deployer
	python3 -m pip install --user -r requirements.txt
	ci/tools.sh

secrets: ## Create or complete the encrypted secrets file
	python3 scripts/make-secrets.py

# Asks for the sudo password once; ASK_SUDO=0 where sudo needs none.
ASK_SUDO ?= 1

deploy: ## Build or update every lab (LAB=<name> for one, ASK_SUDO=0, ARGS="--check --diff" to preview)
	ansible-playbook -i labs/common/inventory.py labs/common/deploy.yml $(if $(LAB),--limit $(LAB)) $(if $(filter 1,$(ASK_SUDO)),--ask-become-pass) $(ARGS)

check: lint leaks diagram-check ## Run the checks CI runs, except the image scan and the test

lint: ## YAML, Ansible, shell, workflow, compose checks
	ci/lint.sh

leaks: ## Secret scan and placeholder check
	ci/leaks.sh

images: ## Vulnerability scan of every pinned image
	ci/images.sh

diagram: ## Draw docs/infrastructure.svg from labs/ and services/
	ci/diagram.sh

diagram-check: ## Fail when docs/infrastructure.svg is stale
	ci/diagram.sh --check

test: ## End-to-end test on a THROWAWAY machine (INFRAFLOW_THROWAWAY_HOST=1)
	ci/test.sh
