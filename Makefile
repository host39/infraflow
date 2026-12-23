# Infraflow: everything runs from the deployer. Private files live in
# INFRAFLOW_HOME, outside this repository (docs/SECRETS.md).
INFRAFLOW_HOME ?= $(HOME)/.config/infraflow
export INFRAFLOW_HOME
export SOPS_AGE_KEY_FILE ?= $(INFRAFLOW_HOME)/age.key
export PATH := $(CURDIR)/.cache/bin:$(PATH)

.PHONY: help setup secrets steps plan deploy audit check lint leaks images diagram diagram-check test

help: ## Show the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install Ansible, linters and the pinned tools on the deployer
	python3 -m pip install --user -r requirements.txt
	ci/tools.sh

secrets: ## Create or complete the encrypted secrets file
	python3 scripts/make-secrets.py

# Asks for the sudo password once; ASK_SUDO=0 where sudo needs none.
ASK_SUDO ?= 1
PLAYBOOK = ansible-playbook main.yml $(if $(LAB),--limit $(LAB)) $(if $(TAGS),--tags $(TAGS)) $(if $(filter 1,$(ASK_SUDO)),--ask-become-pass)

steps: ## List every step and task of main.yml in order, without connecting (LAB=<name> for one)
	ansible-playbook main.yml --list-tasks $(if $(LAB),--limit $(LAB)) $(if $(TAGS),--tags $(TAGS))

plan: ## Show what a deploy would change on the machines, changing nothing (LAB=, TAGS=)
	$(PLAYBOOK) --check --diff $(ARGS)

deploy: ## Build or update the machines in main.yml (LAB=<name> for one, TAGS=<step> for one step)
	$(PLAYBOOK) $(ARGS)

audit: ## Run a Lynis security audit on the machines and show its findings (LAB=<name> for one)
	ansible $(or $(LAB),all) --become $(if $(filter 1,$(ASK_SUDO)),--ask-become-pass) -m ansible.builtin.command -a "lynis audit system --quick --no-colors"

check: lint leaks diagram-check ## Run the checks CI runs, except the image scan and the test

lint: ## YAML, Ansible, shell, workflow, compose checks
	ci/lint.sh

leaks: ## Secret scan and placeholder check
	ci/leaks.sh

images: ## Vulnerability scan of every pinned image
	ci/images.py

diagram: ## Build docs/diagram.html from main.yml, inventory.yml, labs/ and services/
	ci/diagram.sh

diagram-check: ## Fail when docs/diagram.html is stale
	ci/diagram.sh --check

test: ## End-to-end test on a THROWAWAY machine (INFRAFLOW_THROWAWAY_HOST=1)
	ci/test.sh
