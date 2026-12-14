# Единый командный интерфейс проекта.
# На Windows используйте make из Git for Windows/MSYS2 или scripts\dev.ps1.

PYTHON ?= python
FILE ?=

ifeq ($(OS),Windows_NT)
VENV_PYTHON := .venv/Scripts/python.exe
else
VENV_PYTHON := .venv/bin/python
endif

.PHONY: help setup run test coverage mutate quality lint sast format migrate backup restore verify

help:
	@echo make setup            initial setup: venv, dependencies, .env, schema
	@echo make run              run application on 127.0.0.1:8000
	@echo make test             automated tests
	@echo make coverage         tests with coverage reports and threshold 60
	@echo make mutate           check that tests detect changed conditions
	@echo make quality          ruff format --check and ruff check
	@echo make lint             ruff check only
	@echo make sast             bandit security analysis
	@echo make format           format code with ruff
	@echo make migrate          apply database schema
	@echo make backup           create database backup
	@echo make restore FILE=... restore database from backup
	@echo make verify           full local verification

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

format:
	$(VENV_PYTHON) -m ruff format .
	$(VENV_PYTHON) -m ruff check --fix .

migrate:
	$(VENV_PYTHON) -m scripts.migrate

backup:
	$(VENV_PYTHON) -m scripts.backup

restore:
	$(VENV_PYTHON) -m scripts.restore $(FILE)

verify:
	$(VENV_PYTHON) -m ruff format --check .
	$(VENV_PYTHON) -m ruff check .
	$(VENV_PYTHON) -m pytest -q
	$(VENV_PYTHON) -m scripts.smoke
