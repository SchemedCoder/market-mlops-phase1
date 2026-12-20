.PHONY: install up down mlflow ingest features train pipeline test lint

PYTHON ?= .venv/bin/python
MLFLOW ?= .venv/bin/mlflow
PYTEST ?= .venv/bin/pytest
RUFF ?= .venv/bin/ruff
POSTGRES_USER ?= mlops_user
POSTGRES_PASSWORD ?= mlops_password
POSTGRES_DB ?= mlflow_db
POSTGRES_PORT ?= 5432

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements-dev.txt

up:
	docker compose up -d

down:
	docker compose down

mlflow:
	$(MLFLOW) server \
		--backend-store-uri postgresql+psycopg2://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@localhost:$(POSTGRES_PORT)/$(POSTGRES_DB) \
		--default-artifact-root ./mlartifacts \
		--host 127.0.0.1 --port 5000

ingest:
	$(PYTHON) src/01_ingest_market.py

features:
	$(PYTHON) src/02_duckdb_features.py

train:
	$(PYTHON) src/03_train_mlflow.py

pipeline:
	$(PYTHON) src/run_pipeline.py

test:
	$(PYTEST)

lint:
	$(RUFF) check src tests
