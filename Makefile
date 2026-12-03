.DEFAULT_GOAL := help
PYTHON ?= python

.PHONY: help install run demo test smoke lint fix docker extension benchmark doctor data

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install:  ## Install Python dependencies
	$(PYTHON) -m pip install -r requirements.txt

run:  ## Start the API + web UI (http://localhost:8000)
	$(PYTHON) run.py

demo:  ## Start with pre-seeded demo stories
	$(PYTHON) run.py --seed-demo

test:  ## Run the full test suite
	$(PYTHON) -m pytest tests/ -q

smoke:  ## Fast smoke tests only
	$(PYTHON) -m pytest tests/smoke/ -q

lint:  ## Static checks (ruff)
	ruff check .

fix:  ## Auto-fix lint issues
	ruff check . --fix

docker:  ## Build and start the full stack (API, Qdrant, Postgres, Redis)
	docker compose up --build

extension:  ## Package the browser extension as dist/netsentry-extension.zip
	mkdir -p dist && cd extension && zip -qr ../dist/netsentry-extension.zip . -x 'tests/*' 'README.md' 'package.json'

benchmark:  ## Fetch datasets and run the held-out-source content benchmark
	$(PYTHON) scripts/fetch_datasets.py hindi ifnd
	$(PYTHON) scripts/benchmark_content.py --datasets hindi ifnd

doctor:  ## Check the local setup (ports, API key, a real /v1/check round trip)
	$(PYTHON) scripts/doctor.py

data:  ## Fetch the public fact-check datasets and preview the knowledge-base import (dry run)
	$(PYTHON) scripts/fetch_datasets.py fakecovid hindi
	$(PYTHON) scripts/ingest_datasets.py --dry-run
