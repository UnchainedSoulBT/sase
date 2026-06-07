# agentic-sase-ops-demo — developer workflow shortcuts.
# All targets assume the local .venv created by `make venv`.

VENV    := .venv
PY      := $(VENV)/bin/python
PIP     := $(VENV)/bin/pip
RUFF    := $(VENV)/bin/ruff
PYTEST  := $(VENV)/bin/pytest
SASEOPS := $(VENV)/bin/sase-ops

.DEFAULT_GOAL := help

.PHONY: help venv install install-graph lint fmt test demo eval check clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

venv:  ## Create the local virtual environment
	python3 -m venv $(VENV)

install: venv  ## Install the package (editable) with dev extras
	$(PIP) install --upgrade pip >/dev/null
	$(PIP) install -e '.[dev]'

install-graph: install  ## Also install the optional LangGraph backend
	$(PIP) install -e '.[dev,graph]'

lint:  ## Lint with ruff
	$(RUFF) check .

fmt:  ## Auto-format with ruff
	$(RUFF) format .
	$(RUFF) check . --fix

test:  ## Run the test suite
	$(PYTEST)

demo:  ## Run a sample request end-to-end (auto-approved)
	$(SASEOPS) ask "Block the phishing domain evil-login.com at the gateway" --auto-approve

eval:  ## Run the offline eval harness
	$(SASEOPS) eval

check: lint test eval  ## Lint + test + eval (CI gate)

clean:  ## Remove venv, caches, and runtime logs
	rm -rf $(VENV) .pytest_cache .ruff_cache logs
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
