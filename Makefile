# Единый командный интерфейс проекта.
# На Windows используйте make из Git for Windows/MSYS2 или scripts\dev.ps1.

PYTHON ?= python
FILE ?=

ifeq ($(OS),Windows_NT)
VENV_PYTHON := .venv/Scripts/python.exe
else
VENV_PYTHON := .venv/bin/python
endif

# container-check не использует зависимости приложения: на Linux-ВМ без .venv
# достаточно системного python3.
CONTAINER_PYTHON ?= $(if $(wildcard $(VENV_PYTHON)),$(VENV_PYTHON),python3)

.PHONY: help setup run test coverage mutate quality lint sast secret-scan dep-audit format migrate migrate-check backup backup-check restore verify up down container-check

help:
	@echo make setup            initial setup: venv, dependencies, .env, schema
	@echo make run              run application on 127.0.0.1:8000
	@echo make test             automated tests
	@echo make coverage         tests with coverage reports and threshold 60
	@echo make mutate           check that tests detect changed conditions
	@echo make quality          ruff format --check and ruff check
	@echo make lint             ruff check only
	@echo make sast             bandit security analysis
	@echo make secret-scan     search secrets in source and workflow files
	@echo make dep-audit       audit Python dependencies with pip-audit
	@echo make format           format code with ruff
	@echo make migrate          apply database schema (Alembic)
	@echo make migrate-check    check migrations on a temporary database
	@echo make backup           create database backup
	@echo make backup-check     safe backup/restore check on a temporary database
	@echo make restore FILE=... restore database from backup
	@echo make verify           full local verification
	@echo make up               start containers (app + PostgreSQL)
	@echo make down             stop containers
	@echo make container-check  check running containers

setup:
	$(PYTHON) -m scripts.setup

run:
	$(VENV_PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

test:
	$(VENV_PYTHON) -m pytest -q

coverage:
	$(VENV_PYTHON) -m pytest --cov=app --cov-report=term-missing --cov-report=xml --cov-report=html --junitxml=junit.xml --cov-fail-under=60 -q

mutate:
	$(VENV_PYTHON) -m scripts.mutation_check

quality:
	$(VENV_PYTHON) -m ruff format --check .
	$(VENV_PYTHON) -m ruff check .

lint:
	$(VENV_PYTHON) -m ruff check .

sast:
	$(VENV_PYTHON) -m bandit -r app -f txt -o bandit.txt

secret-scan:
	$(VENV_PYTHON) -m scripts.secret_scan

dep-audit:
	$(VENV_PYTHON) -m pip_audit -r requirements.txt

format:
	$(VENV_PYTHON) -m ruff format .
	$(VENV_PYTHON) -m ruff check --fix .

migrate:
	$(VENV_PYTHON) -m scripts.migrate

migrate-check:
	$(VENV_PYTHON) -m scripts.migration_check

backup:
	$(VENV_PYTHON) -m scripts.backup

backup-check:
	$(VENV_PYTHON) -m scripts.backup_check

restore:
	$(VENV_PYTHON) -m scripts.restore $(FILE)

verify:
	$(VENV_PYTHON) -m ruff format --check .
	$(VENV_PYTHON) -m ruff check .
	$(VENV_PYTHON) -m bandit -r app -f txt -o bandit.txt
	$(VENV_PYTHON) -m pytest --cov=app --cov-report=term-missing --cov-fail-under=60 -q
	$(VENV_PYTHON) -m scripts.smoke
	$(VENV_PYTHON) -m scripts.migration_check
	$(VENV_PYTHON) -m scripts.backup_check
	@echo "make verify: all checks passed"

up:
	docker compose up --build -d

down:
	docker compose down

container-check:
	$(CONTAINER_PYTHON) -m scripts.container_check
